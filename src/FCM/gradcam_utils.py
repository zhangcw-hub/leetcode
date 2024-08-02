import cv2
import numpy as np

import argparse
from PIL import Image
from utils import *
from model.WDNet import *
from model.BVMR import *
from model.SplitNet import *
from tqdm import tqdm
import psnr_and_ssim_grad
from psnr_and_ssim_grad import psnrloss,ssim, mse_w_w_tensor,mse_w_w, psnrloss_tensor,mse
import pytorch_ssim_change as pytorch_ssim
from  torchvision import utils as vutils

import psnr_and_ssim_grad
from psnr_and_ssim_grad import psnrloss,ssim,rmse,mse,mse_np,mse_w_w
import pytorch_ssim_change as pytorch_ssim

import torch.nn.functional as F
# 负责信息获取
class ActivationsAndGradients:
    """ Class for extracting activations and
    registering gradients from targeted intermediate layers """

    def __init__(self, model, optimizer,target_layers, reshape_transform):
        self.model = model
        self.optimizer = optimizer
        self.gradients = []
        self.activations = []
        self.reshape_transform = reshape_transform
        self.handles = []
        self.ssim = pytorch_ssim.SSIM()
        # 遍历传入的target layer层的list
        for target_layer in target_layers:
            # 注册正向传播的钩子函数，输出数据传给self.save_activation函数
            self.handles.append(
                target_layer.register_forward_hook(
                    self.save_activation))
            # Backward compatibility with older pytorch versions:
            # 注册反向传播的钩子函数，层梯度传给self.save_gradient
            # if语句是判断版本的
            # 钩子函数返回的是元组tuple
            if hasattr(target_layer, 'register_full_backward_hook'):
                self.handles.append(
                    target_layer.register_full_backward_hook(
                        self.save_gradient))
            else:
                self.handles.append(
                    target_layer.register_backward_hook(
                        self.save_gradient))

    # 获取指定网络层结构输出，保存在self.activations中
    def save_activation(self, module, input, output):
        activation = output
        if self.reshape_transform is not None:
            activation = self.reshape_transform(activation)
        self.activations.append(activation.cpu().detach())

    # 获取指定网络层梯度，保存在self.gradients中
    def save_gradient(self, module, grad_input, grad_output):
        # Gradients are computed in reverse order
        grad = grad_output[0]
        if self.reshape_transform is not None:
            grad = self.reshape_transform(grad)
        # 注意，每次放入都是放在第一位，（反向传播方向相反）
        self.gradients = [grad.cpu().detach()] + self.gradients

    # x是一个batch数据
    # 要改
    # 这里model返回的是多个量
    def __call__(self, x):
        # 先清空过往信息
        self.gradients = []
        self.activations = []
        # start_pred_target, start_mask, start_alpha, start_w, start_I_watermark = self.model(x.float())
        pred_target, mask = self.optimizer.Clean_with_img(x.float())

        # input_tensor = pred_target.clone().detach().cpu()
        # # 反归一化
        # # input_tensor = unnormalize(input_tensor)
        # # 去掉批次维度
        # input_tensor = input_tensor.squeeze()
        # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        # input_tensor = input_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # # 转成pillow
        # im = Image.fromarray(input_tensor)
        # # im.save(os.path.join("./",'example-%s.jpg')%(self.optimizer.model_name))

        return pred_target

    def release(self):
        for handle in self.handles:
            handle.remove()


# 负责热力图生成
class GradCAM:
    def __init__(self,model,target_layers, mask,optimizer,reshape_transform=None,use_cuda=False):
        self.model = model.eval()
        # 要改不需要这个
        self.target_layers = target_layers
        self.reshape_transform = reshape_transform
        self.cuda = use_cuda
        self.mask = mask
        self.optimizer = optimizer
        self.ssim = pytorch_ssim.SSIM()
        # 是否使用GPU
        if self.cuda:
            self.model = model.cuda()
        # 设置方法类,用于捕获正向传播的目标特征层的输出,和反向传播目标特征层的梯度
        self.activations_and_grads = ActivationsAndGradients(
            self.model, self.optimizer, target_layers, reshape_transform)

    """ Get a vector of weights for every channel in the target layer.
        Methods that return weights channels,
        will typically need to only implement this function. """

    # 对梯度信息中的高度和宽度求均值，返回的就是每一个通道的权重
    @staticmethod
    def get_cam_weights(grads):
        return np.mean(grads, axis=(2, 3), keepdims=True)

    @staticmethod
    def get_loss(img1, img2, mask):
        loss = 0
        ssim = pytorch_ssim.SSIM()
        # 从模型输出中，拿出指定类的输出值
        # 要改，改成全图rmse，水印位置rmse，和总和结果，都试试
        # for i in range(len(target_category)):
        lossg = 10*torch.sqrt(mse_w_w_tensor(img1* torch.from_numpy(mask[0]/256).cuda(), img2.cuda()* torch.from_numpy(mask[0]/256).cuda(), np.sum(np.float64(mask[0]/256))) + 1e-8)
        lossk = 1*torch.sqrt(F.mse_loss(img2.float(), img1.float())+ 1e-8) 
        loss = lossg
        #loss = lossk + lossg

        psnr_res = psnrloss(img1, img2)
        ssim_res = ssim(img1, img2).item()
        mse_res = mse(img1, img2)
        rmse_res = rmse(img1, img2)
        rmse_w_w_res = np.sqrt(mse_w_w(img2.cpu().detach()* (mask/256), img1.cpu().detach()* (mask/256), np.sum(np.float64(mask/256))))
        print("PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(psnr_res, ssim_res, mse_res, rmse_res, rmse_w_w_res))
        return loss

    # 有了俩参数后，计算cam
    def get_cam_image(self, activations, grads):
        # 用grad求权重
        weights = self.get_cam_weights(grads)
        # 用权重对层的输出加权求和
        # weights和activations通道数相同，weight每个通道是一个值，activations是向量
        weighted_activations = weights * activations
        cam = weighted_activations.sum(axis=1)

        return cam

    @staticmethod
    def get_target_width_height(input_tensor):
        width, height = input_tensor.size(-1), input_tensor.size(-2)
        return width, height

    # 获取应有的信息后，计算cam
    def compute_cam_per_layer(self, input_tensor):
        # 将正向传播的特征层输出提取出来
        activations_list = [a.cpu().data.numpy()
                            for a in self.activations_and_grads.activations]
        # 提取反向传播梯度
        grads_list = [g.cpu().data.numpy()
                      for g in self.activations_and_grads.gradients]
        # 得到输入原图的宽高
        target_size = self.get_target_width_height(input_tensor)

        cam_per_target_layer = []
        # Loop over the saliency image from every layer

        # 遍历俩list，加权生成cam
        # 比较复杂是因为这里是为了实现多个图片的生成
        for layer_activations, layer_grads in zip(activations_list, grads_list):
            # 调用方法计算cam，（大小还不对）
            cam = self.get_cam_image(layer_activations, layer_grads)
            # 把小于0的数值置0（relu）
            cam[cam < 0] = 0  # works like mute the min-max scale in the function of scale_cam_image
            # 修改成输入图大小
            scaled = self.scale_cam_image(cam, target_size)
            # 保存结果
            cam_per_target_layer.append(scaled[:, None, :])
        return cam_per_target_layer

    def aggregate_multi_layers(self, cam_per_target_layer):
        cam_per_target_layer = np.concatenate(cam_per_target_layer, axis=1)
        cam_per_target_layer = np.maximum(cam_per_target_layer, 0)
        result = np.mean(cam_per_target_layer, axis=1)
        return self.scale_cam_image(result)

    # 缩放CAM
    @staticmethod
    def scale_cam_image(cam, target_size=None):
        result = []
        for img in cam:
            img = img - np.min(img)
            img = img / (1e-7 + np.max(img))
            if target_size is not None:
                img = cv2.resize(img, target_size)
            result.append(img)
        result = np.float32(result)

        return result

    # input_tensor图片向量，target_category是类编号
    def __call__(self, input_tensor, target_category=None):

        if self.cuda:
            input_tensor = input_tensor.cuda()
        

        # 正向传播得到网络输出logits(未经过softmax)
        output = self.activations_and_grads(input_tensor)
        # 判断target_category是否为int
        # 要改，不需要
        # if isinstance(target_category, int):
        #     # 这里的目的是一次性求多个图片的grad-cam
        #     target_category = [target_category] * input_tensor.size(0)

        # # 如果target_category是none，也就是未指定类型，就用预测结果最大的那个类
        # # 要改，不需要
        # if target_category is None:
        #     target_category = np.argmax(output.cpu().data.numpy(), axis=-1)
        #     print(f"category id: {target_category}")
        # else:
        #     assert (len(target_category) == input_tensor.size(0))

        self.model.zero_grad()
        # 要改，改整个loss的计算方式
        loss = self.get_loss(output, input_tensor,self.mask)
        loss.backward(retain_graph=True)

        # In most of the saliency attribution papers, the saliency is
        # computed with a single target layer.
        # Commonly it is the last convolutional layer.
        # Here we support passing a list with multiple target layers.
        # It will compute the saliency image for every image,
        # and then aggregate them (with a default mean aggregation).
        # This gives you more flexibility in case you just want to
        # use all conv layers for example, all Batchnorm layers,
        # or something else.

        # 计算每一层的cam，输入的原图，拿来做大小缩放的参考
        cam_per_layer = self.compute_cam_per_layer(input_tensor)
        # print("===")
        # print(type(cam_per_layer))
        # print(cam_per_layer[0].shape)
        # aggregate_multi_layers将所有网络层的cam融合，只有一张图则没有作用
        print((np.array(cam_per_layer)).shape)
        return self.aggregate_multi_layers(cam_per_layer)

    def __del__(self):
        self.activations_and_grads.release()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, exc_tb):
        self.activations_and_grads.release()
        if isinstance(exc_value, IndexError):
            # Handle IndexError here...
            print(
                f"An exception occurred in CAM with block: {exc_type}. Message: {exc_value}")
            return True


# 叠加热力图（并且变成彩色热力图）
def show_cam_on_image(img: np.ndarray,
                      mask: np.ndarray,
                      use_rgb: bool = False,
                      colormap: int = cv2.COLORMAP_JET) -> np.ndarray:
    """ This function overlays the cam mask on the image as an heatmap.
    By default the heatmap is in BGR format.

    :param img: The base image in RGB or BGR format.
    :param mask: The cam mask.
    :param use_rgb: Whether to use an RGB or BGR heatmap, this should be set to True if 'img' is in RGB format.
    :param colormap: The OpenCV colormap to be used.
    :returns: The default image with the cam overlay.
    """
    # 将热力图转化成彩色图片
    heatmap = cv2.applyColorMap(np.uint8(255 * mask), colormap)
    # 如果使用rgb，就将bgr转成rgb
    if use_rgb:
        heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
    # 再除以255，再缩小回0-1
    heatmap = np.float32(heatmap) / 255

    if np.max(img) > 1:
        raise Exception(
            "The input image should np.float32 in the range [0, 1]")

    # 叠加
    cam = heatmap + img
    # 除以最大值，避免溢出1
    cam = cam / np.max(cam)
    # 再乘以255进行放大，同时转成uint8的整数像素值
    return np.uint8(255 * cam)


def center_crop_img(img: np.ndarray, size: int):
    h, w, c = img.shape

    if w == h == size:
        return img

    if w < h:
        ratio = size / w
        new_w = size
        new_h = int(h * ratio)
    else:
        ratio = size / h
        new_h = size
        new_w = int(w * ratio)

    img = cv2.resize(img, dsize=(new_w, new_h))

    if new_w == size:
        h = (new_h - size) // 2
        img = img[h: h+size]
    else:
        w = (new_w - size) // 2
        img = img[:, w: w+size]

    return img
