import torch
from torch.utils.tensorboard import SummaryWriter

import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as transforms
import numpy as np
import gym
from matplotlib import pyplot as plt
import os
import random
import rl_trick_env_mmask as rl_env

from generate_wm import generate_watermark_determined, generate_watermark_ori

import argparse
from PIL import Image
from utils import *
from model.WDNet import *
from model.BVMR import *
from model.SplitNet import *
from tqdm import tqdm
import psnr_and_ssim
from psnr_and_ssim import psnrloss,ssim,rmse,mse,mse_np,mse_w_w
import pytorch_ssim_change as pytorch_ssim
from  torchvision import utils as vutils

from gradcam_utils import GradCAM, show_cam_on_image, center_crop_img

import nni
# 默认参数
# params = {
#     'Lambda': 1.0,
#     'Loss_rate': 1
# } # 这里的参数在后面添加到模型中，以params['dropout_rate']等替换原来的参数
# params = {
#     'Lambda': 10.0,
# }
# params = {
#     'board': 3.0,
# } 
# params = {
#     'compress': 60
# } 
# params = {
#     'gaussian_std': 0.1
# } 
# tuner_params = nni.get_next_parameter() # 获得下一组搜索空间中的参数
# params.update(tuner_params) # 更新参数

# Lambda = params['Lambda']
# Loss_rate = params['Loss_rate']
# board = params['board']
# compress = params['compress']
# gaussian_std = params['gaussian_std']
board = 0.75
# Lambda = 0.6
# Loss_rate = 4
gaussian_std = 0.8223
compress = 30
Lambda = 10
Loss_rate = 10



action_number = 6

torch.manual_seed(0)#如果你觉得定了随机种子不能表达代码的泛化能力，你可以把这两行注释掉
# env.seed(0)
RENDER=False
# EP_MAX = 25
# EP_LEN = 60
EP_MAX = 10
EP_LEN = 40
GAMMA = 0.9
LAMDA = 0.95
A_LR = 0.0001
C_LR = 0.0003
BATCH = 20
A_UPDATE_STEPS = 10
C_UPDATE_STEPS = 10
METHOD = [
    dict(name='kl_pen', kl_target=0.01, lam=0.5),   # KL penalty
    dict(name='clip', epsilon=0.2),                 # Clipped surrogate objective, find this is better
][1]        # choose the method for optimization
Switch=0
writer = SummaryWriter('./ppo_log/train/trick')

def IOU(img1, img2):
    # np.set_printoptions(threshold=np.inf)
    plus = img1 + img2
    cross = img1 * img2
    
    plus[plus > 1] = 1

    plus_sum = np.sum(plus)
    cross_sum = np.sum(cross)
    return cross_sum/plus_sum

def gaussian(img, mean, std):
    c, h, w = img.shape
    noise = torch.randn([c, h, w])*std + mean
    return noise


class Fitness():
    def __init__(self, args, wm_removed_optimizer, pop_dimen, img_source_org, seed, root_logo):
        self.args = args
        self.wm_removed_optimizer = wm_removed_optimizer
        self.pop_dimen = pop_dimen
        self.img_source_org = img_source_org
        self.root_logo = root_logo
        self.seed = seed
        self.ssim = pytorch_ssim.SSIM()

        # 生成最开始用户本应该使用的加水印的图
        self.wm_base, self.mask_base = generate_watermark_ori(img_source_org, root_logo, self.seed)
        self.wm_base = torch.unsqueeze(self.wm_base.cuda(), 0)

        self.mid_img = self.wm_base.clone().detach().cpu()
        self.mid_img_pred = self.wm_base.clone().detach().cpu()

    # 一张一张水印图片的生成，算对抗样本
    def generate_ae(self, pop_i):
        adv, adv_pred, adv_mask, mask = self.wm_removed_optimizer.DI_PGD_Attack_ga_mmask(self.img_source_org, self.root_logo, self.seed, pop_i, self.pop_dimen)
        self.mid_img = adv
        self.mid_img_pred = adv_pred

    def get_index(self, img1, img2):
        mask1 = self.mask_base[0]

        psnr_res = psnrloss(img1, img2)
        ssim_res = self.ssim(img1, img2).item()
        mse_res = mse(img1, img2)
        rmse_res = rmse(img1, img2)
        rmse_w_w_res = np.sqrt(mse_w_w(img2.cpu().detach()* (mask1/256), img1.cpu().detach()* (mask1/256), np.sum(np.float64(mask1/256))))

        return psnr_res, ssim_res, mse_res, rmse_res, rmse_w_w_res

    # 算适应度，也就是三个指标和
    def get_fitness(self):
        psnr_res, ssim_res, mse_res, rmse_res, rmse_w_w_res = self.get_index(self.mid_img, self.mid_img_pred)
        print(psnr_res, ssim_res, mse_res, rmse_res, rmse_w_w_res)
        return rmse_w_w_res + 10


# 生成种群函数
def Generate_population(pop_num, pop_dimen, fitness):
    #种群，为数组形式
    pop = np.zeros((pop_num,pop_dimen)) 
    #种群个体适应度值，为数组形式
    fit_res=np.zeros(pop_num)
    for i in range(pop_num):
        count = 0
        for j in range(pop_dimen):
            if count == 2:
                pop[i][j] = np.random.randint(low=0, high=360)
                count = 0
            else:
                pop[i][j] = np.random.randint(low=0, high=256-70)
                count = count + 1 
        # 计算适应度
        fitness.generate_ae(pop[i])
        fit_res[i] = fitness.get_fitness()
    #获取当前最优解bestpop和最优适应度值bestfit
    bestpop, bestfit = pop[fit_res.argmax()].copy(), fit_res.max()
    #bestfitness保存每次迭代中的最优适应度值，为数组形式
    # bestfitness=np.zeros(iterators)
    return pop, fit_res, bestpop, bestfit

# 轮盘赌方法:https://blog.csdn.net/weixin_39068956/article/details/105121469
#选择函数，三个参数：种群个体、种群数量、适应度值
# 适应度是所有个体的适应度数组
# 种群迭代,输出的是通过轮盘赌的带有一定随机性的当代个体,输出的个体数 = 输入个体数（轮盘上肯定有小于这个概论的样本）
def select(population,population_size,fitness):
    #fitness_proportion用来保存每个个体的选择概率
    fitness_proportion = []
    #计算适应度之和
    fitness_sum = 0
    for i in range(population_size):
        fitness_sum += fitness[i]   
    #计算每个个体的选择概率(注意,这个是正向的,得找个数取个反)
    for i in range(population_size):
        fitness_proportion.append(fitness[i] / fitness_sum)
    #pie_fitness保存每个个体的累计概率
    pie_fitness = []
    cumsum = 0.0
    for i in range(population_size):
        pie_fitness.append(cumsum + fitness_proportion[i])  #pie_fitness为由1到i个个体相加的适应度和组成的list
        cumsum += fitness_proportion[i]  #所有个体生存率之和
    # 生成随机数在轮盘上选点[0, 1)
    random_selection = []
    for i in range(population_size):
        random_selection.append(random.random())   #返回随机生成的一个实数，它在[0,1)范围内。
    # 选择新种群
    new_population = []
    random_selection_id = 0
    while random_selection_id < population_size:
        #随机数处于个体对应的累计区间时，则将这个个体赋给新种群
        for i in range(population_size):
            if random_selection[random_selection_id] < pie_fitness[i]:
                new_population.append(population[i])
                break
        random_selection_id += 1
    population = new_population
    return population


def crosscover(population,population_size,pc,dimen):
    for i in range(0, population_size - 1, 2):  #每两个一对
        #如果生成的随机数小于交叉概率
        if random.random() < pc:
            # 随机选择交叉点,random.randint(0, dimen-1),返回[0,dimen-1]之间的整数
            change_point = random.randint(0, (dimen/3) - 1)
            temp1 = []
            temp2 = []
            #两个个体在交叉点进行交换
            change_point = change_point * 3 - 1
            temp1.extend(population[i][0: change_point])
            temp1.extend(population[i + 1][change_point:])
            temp2.extend(population[i + 1][0: change_point])
            temp2.extend(population[i][change_point:])
            population[i] = temp1
            population[i + 1] = temp2
    population = np.array(population)
    return population

def mutation(population,population_size,pm,dimen):
    for i in range(population_size):
        #如果随机生成的数小于变异概率
        if random.random() < pm:
            #随机生成个体中需要进行变异的数的数量mutation_num
            mutation_num = random.randint(0, (dimen/3) - 1)
            #随机选择个体中mutation_num个数进行重新赋值
            for j in range(mutation_num):
                mutation_point = random.randint(0, (dimen/3)-1)
                # 随机选择三个小基因
                chose_min_point = random.randint(0, 2)
                if chose_min_point == 2:
                    population[i][(mutation_point*3-1) + chose_min_point] = np.random.uniform(low=0, high=360)
                else:
                    population[i][(mutation_point*3-1) + chose_min_point] = np.random.uniform(low=0, high=256)
    population = np.array(population)
    return population

def random_noise(width, height, nc):
    '''Generator a random noise image from numpy.array.

    If nc is 1, the Grayscale image will be created.
    If nc is 3, the RGB image will be generated.

    Args:
        nc (int): (1 or 3) number of channels.
        width (int): width of output image.
        height (int): height of output image.
    Returns:
        PIL Image.
    '''
    img = (np.random.rand(width, height, nc)*255).astype(np.uint8)
    if nc == 3:
        img = Image.fromarray(img, mode='RGB')
    elif nc == 1:
        img = Image.fromarray(np.squeeze(img), mode='L')
    else:
        raise ValueError(f'Input nc should be 1/3. Got {nc}.')
    return img

def main():
    #解的取值范围
    rangepop_1=[0,256-70]
    rangepop_2=[0,360]
    #种群数量,50改成30
    # pn = 30
    pn =1
    #迭代次数，100改成50次
    # iterators = 50
    iterators = 0
    #交叉概率
    pc = 0.6
    #变异概率
    pm = 0.05
    #解的维度信息.3*50，改成80*3
    dimen = 80*3

    total_psnr_clean_white = 0
    total_ssim_clean_white = 0
    total_mse_clean_white = 0
    total_rmse_clean_white = 0
    total_rmse_w_w_clean_white = 0

    total_psnr_iwv_white = 0
    total_ssim_iwv_white = 0
    total_mse_iwv_white = 0
    total_rmse_iwv_white = 0
    total_rmse_w_w_iwv_white = 0

    total_psnr_iwvb_white = 0
    total_ssim_iwvb_white = 0
    total_mse_iwvb_white = 0
    total_rmse_iwvb_white = 0
    total_rmse_w_w_iwvb_white = 0

    total_psnr_di_pgd_white = 0
    total_ssim_di_pgd_white = 0
    total_mse_di_pgd_white = 0
    total_rmse_di_pgd_white = 0
    total_rmse_w_w_di_pgd_white = 0

    total_psnr_ga_white = 0
    total_ssim_ga_white = 0
    total_mse_ga_white = 0
    total_rmse_ga_white = 0
    total_rmse_w_w_ga_white = 0

    total_iou_clean_white = 0
    total_iou_iwv_white = 0
    total_iou_mmark_white = 0

# ===

    total_psnr_clean_black = 0
    total_ssim_clean_black = 0
    total_mse_clean_black = 0
    total_rmse_clean_black = 0
    total_rmse_w_w_clean_black = 0

    total_psnr_iwv_black = 0
    total_ssim_iwv_black = 0
    total_mse_iwv_black = 0
    total_rmse_iwv_black = 0
    total_rmse_w_w_iwv_black = 0

    total_psnr_iwvb_black = 0
    total_ssim_iwvb_black = 0
    total_mse_iwvb_black = 0
    total_rmse_iwvb_black = 0
    total_rmse_w_w_iwvb_black = 0

    total_psnr_di_pgd_black = 0
    total_ssim_di_pgd_black = 0
    total_mse_di_pgd_black = 0
    total_rmse_di_pgd_black = 0
    total_rmse_w_w_di_pgd_black = 0

    total_psnr_ga_black = 0
    total_ssim_ga_black = 0
    total_mse_ga_black = 0
    total_rmse_ga_black = 0
    total_rmse_w_w_ga_black = 0

    total_iou_clean_black = 0
    total_iou_iwv_black = 0
    total_iou_mmark_black = 0

    # 加载去水印环境参数
    mean = (0.0, 0.0, 0.0)
    std = (1.0, 1.0, 1.0)
    # 改变维度
    mu = torch.tensor(mean).view(3, 1, 1).cuda()
    std = torch.tensor(std).view(3, 1, 1).cuda()
    upper_limit = ((1 - mu) / std)
    lower_limit = ((0 - mu) / std)
    # 加载参数
    epsilon = (args.epsilon / 255.) / std
    start_epsilon = (args.start_epsilon / 255.) / std
    step_alpha = (args.step_alpha / 255.) / std
    np.random.seed(args.seed)

    # 加载去水印白盒模型参数
    if args.model == 'WDNet':
        # 构建WDNet的生成器 GAN，(通道数，类别数)
        model = generator(3, 3)
        model.eval()
        # 把整个WDNet封装进一个类里面，方面后面调用和做进一步的使用
        # 这个方法常可以用在使用别人的模型做实验的时候使用。
        optimizer = WDNet_WV(model,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit)
        # 将训练好的模型加载，这个要自己下载
        model.load_state_dict(torch.load(os.path.join(args.load_path), map_location='cpu'))
        model.cuda()
    elif args.model == 'BVMR':
        _opt = load_globals('./', {}, override=False)
        _device = torch.device('cuda')
        model = init_nets(_opt, './', _device, 11).eval()
        optimizer = BVMR_WV(model,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit)
    elif args.model == 'SplitNet':
        model = models.__dict__['vvv4n']().cuda()
        model.load_state_dict(torch.load('./SplitNet.pth.tar')['state_dict'])
        model.eval()
        optimizer = SplitNet_WV(model, args, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit)


    # 加载黑盒模型参数
    if args.black_model == 'WDNet':
        model_test = generator(3, 3)
        model_test.eval()
        optimizer_test = WDNet_WV(model_test,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit)
        model_test.load_state_dict(torch.load(os.path.join(args.load_path), map_location='cpu'))
        model_test.cuda()
    elif args.black_model == 'BVMR':
        _opt_test = load_globals('./', {}, override=False)
        _device_test = torch.device('cuda')
        model_test = init_nets(_opt_test, './', _device_test, 11).eval()
        optimizer_test = BVMR_WV(model_test,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit)
    elif args.black_model == 'SplitNet':
        model_test = models.__dict__['vvv4n']().cuda()
        model_test.load_state_dict(torch.load('./SplitNet.pth.tar')['state_dict'])
        model_test.eval()
        optimizer_test = SplitNet_WV(model_test, args, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit)

    transform_norm = transforms.Compose([transforms.ToTensor()])
    transform_gausianblur = transforms.Compose([transforms.GaussianBlur(kernel_size=3, sigma=gaussian_std)])
    # transform_gausianblur = transforms.Compose([transforms.GaussianBlur(kernel_size=(7, 13), sigma=(9, 11))])

    # target_layers = [model.out_mask]
    # test_target_layers = [model_test.mask_decoder.up_convs[-1].conv2[-1]]

    attack_method = "mmark"
    # board = 0.7
    # for t in tqdm(range(20,40)):
    for t in tqdm(range(0,5000000)):
        # 加载水印图片和logo路径
        # 生成随机数，指定logo
        # logo_index = np.random.randint(1, 161)
        t += 1
        logo_index = np.random.randint(1, 161)
        # 读取Watermark_free_image干净图片路径
        imageJ_path = os.path.join(args.image_path ,'%s.jpg' % (t))
        # 读取logo图片路径
        logo_path = os.path.join(args.logo_path ,'%s.png' % (logo_index))
        # 读取图片并做图像变换
        img_J = Image.open(imageJ_path)
        img_source = transform_norm(img_J)

        img_source = torch.unsqueeze(img_source.cuda(), 0)

        # 初始化随机种子
        seed = np.random.randint(0, 1000)

        # 适应度函数构建
        fit_fun = Fitness(args, optimizer, dimen, img_source, seed, logo_path)

        

        print("White box attack :")
        wm = fit_fun.wm_base
        # 干净加水印图
        clean_tensor = wm.clone().detach().cpu()

        # 加载cam干净图
        clean_cam_tensor = wm.clone().detach().cuda().type(torch.float32)
        # clean_cam_tensor = np.copy(wm.cpu())
        # clean_cam_tensor = clean_cam_tensor.squeeze().type(torch.float32)
        clean_cam_tensor.requires_grad = True
        
        # 反归一化
        # input_tensor = unnormalize(input_tensor)
        去掉批次维度
        clean_tensor = clean_tensor.squeeze()
        # 用来做热力图底子
        mid_img = clean_tensor.clone().detach().cpu()
        # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        clean_tensor = clean_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # 转成pillow
        im_clean = Image.fromarray(clean_tensor)
        # im_clean.save(os.path.join("./res/gradcam/WDNet-white/clean/watermark",'clean-watermark-white-%s.jpg'%t))

        mid_img = mid_img.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()

        # 加载cam掩码图（还不是numpy）
        # print(fit_fun.mask_base.shape)
        mask_ori = np.transpose(fit_fun.mask_base, (1,2,0))
        cam_mask = np.copy(fit_fun.mask_base)
        cam_mask[cam_mask > board] = 1
        cam_mask[board >= cam_mask] = 0
        # # print(cam_mask)
        mask_ori = Image.fromarray(np.uint8((mask_ori/256)*255))
        mmask_ori = cam_mask
        mask_ori.save(os.path.join("./res/gradcam/WDNet-white/clean/mask",'clean-mask-white-%s.jpg'%t))

        # 构造CAM类对象，白盒
        # cam = GradCAM(model=model, optimizer=optimizer ,target_layers=target_layers, mask = cam_mask,use_cuda=True)

        # 构造CAM类对象，黑盒
        cam_adv_black = GradCAM(model=model_test, optimizer=optimizer_test, target_layers=test_target_layers, mask = cam_mask,use_cuda=True)

        # Clean:
        clean_pred, clean_mask = optimizer.Clean_with_img(wm)
        clean_white_psnr, clean_white_ssim, clean_white_mse, clean_white_rmse, clean_white_rmse_w_w = fit_fun.get_index(wm, clean_pred)
        print("Clean: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(clean_white_psnr, clean_white_ssim, clean_white_mse, clean_white_rmse, clean_white_rmse_w_w))
        total_psnr_clean_white += clean_white_psnr
        total_ssim_clean_white += clean_white_ssim
        total_mse_clean_white += clean_white_mse
        total_rmse_clean_white += clean_white_rmse
        total_rmse_w_w_clean_white += clean_white_rmse_w_w

        # 调用类对象，返回热力图list
        # 白盒干净图，直接去
        # print("clean-白盒结果")
        grayscale_cam = cam(input_tensor=clean_cam_tensor)
        # # print(grayscale_cam.shape)
        # # 取出list中的图（只有一张就只取出第一个）
        # grayscale_cam = grayscale_cam[0, :]
        # # 堆叠两个图，并做一下预处理（无大小缩放）
        # # 如果要保存则得看一下格式


        # mid_img = np.array(mid_img, dtype=np.uint8)
        # visualization = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam,
        #                                 use_rgb=True)
        # im = Image.fromarray(visualization)
        # # im.save("example-clean-grad.jpeg")

        # # 算IOU
        # iou_mask_1 = cam_mask[0]
        # iou_mask_2 = grayscale_cam
        # iou_mask_2[iou_mask_2 > board] = 1
        # iou_mask_2[board >= iou_mask_2] = 0
        # clean_white_iou = IOU(iou_mask_1, iou_mask_2)
        # total_iou_clean_white += clean_white_iou
        # print("干净图片-白盒IOU: %s"%clean_white_iou)


        # 保存去除图片
        # 干净加水印图
        clean_pred_tensor = clean_pred.clone().detach().cpu()
        # 反归一化
        # input_tensor = unnormalize(input_tensor)
        # 去掉批次维度
        clean_pred_tensor = clean_pred_tensor.squeeze()
        # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        clean_pred_tensor = clean_pred_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # 转成pillow
        im_clean_pred = Image.fromarray(clean_pred_tensor)
        im_clean_pred.save(os.path.join("./res/gradcam/WDNet-white/clean/remove",'clean-remove-white-%s.jpg'%t))

        # IWV:
        # adv1,adv1_pred, adv1_mask, mask = optimizer.IWV(img_source,logo_path,seed)
        # optimizer.DI_PGD_Attack_image_remove(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_pgd(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_pgd_ti(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_pgd_di(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_ti(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_di_ti(img_source,logo_path,seed,t)
        adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_mmark_w(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_mmark_w_di(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_mmark_w_di_nni(img_source,logo_path,seed,t,Lambda,Loss_rate)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_di(img_source,logo_path,seed,t)
        # adv1,adv1_pred, adv1_mask, mask = optimizer.DI_PGD_Attack_mmark_w_t_nni(img_source,logo_path,seed,t,Lambda,Loss_rate)
        iwv_white_psnr, iwv_white_ssim, iwv_white_mse, iwv_white_rmse, iwv_white_rmse_w_w = fit_fun.get_index(adv1, adv1_pred)
        print("IWV: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(iwv_white_psnr, iwv_white_ssim, iwv_white_mse, iwv_white_rmse, iwv_white_rmse_w_w))
        total_psnr_iwv_white += iwv_white_psnr
        total_ssim_iwv_white += iwv_white_ssim
        total_mse_iwv_white += iwv_white_mse
        total_rmse_iwv_white += iwv_white_rmse
        total_rmse_w_w_iwv_white += iwv_white_rmse_w_w

        # 调用类对象，返回热力图list
        # 白盒干净图，直接去
        # print("iwv-白盒结果")
        # grayscale_cam = cam(input_tensor=adv1)
        # # 取出list中的图（只有一张就只取出第一个）
        # grayscale_cam = grayscale_cam[0, :]
        # # 堆叠两个图，并做一下预处理（无大小缩放）
        # # 如果要保存则得看一下格式

        # mid_img = np.array(mid_img, dtype=np.uint8)
        # visualization = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam,
        #                                 use_rgb=True)
        # im = Image.fromarray(visualization)
        # im.save("example-DI-grad-white.jpeg")

        # # 算IOU
        # iou_mask_1 = cam_mask[0]
        # iou_mask_2 = grayscale_cam
        # iou_mask_2[iou_mask_2 > board] = 1
        # iou_mask_2[board >= iou_mask_2] = 0
        # clean_white_iou = IOU(iou_mask_1, iou_mask_2)
        # total_iou_iwv_white += clean_white_iou
        # print("iwv-白盒IOU: %s"%clean_white_iou)

        # 干净加水印图
        # adv1_tensor = adv1.clone().detach().cpu()
        # # 反归一化
        # # input_tensor = unnormalize(input_tensor)
        # # 去掉批次维度
        # adv1_tensor = adv1_tensor.squeeze()
        # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        # adv1_tensor = adv1_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # # 转成pillow
        # im_adv1 = Image.fromarray(adv1_tensor)
        # # im_adv1.save(os.path.join("./res/gradcam/WDNet-white/iwv/watermark",'iwv-watermark-white-%s.jpg'%t))


        # 去水印图
        # adv1_pred_tensor = adv1_pred.clone().detach().cpu()
        # # 反归一化
        # # input_tensor = unnormalize(input_tensor)
        # # 去掉批次维度
        # adv1_pred_tensor = adv1_pred_tensor.squeeze()
        # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        # adv1_pred_tensor = adv1_pred_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # # 转成pillow
        # im_adv1_pred = Image.fromarray(adv1_pred_tensor)
        # im_adv1_pred.save(os.path.join("./",'di-remove-white.jpg'))

        # IWV_back:
        # adv2,adv2_pred, adv2_mask, mask = optimizer.IWV_back(img_source,logo_path,seed)
        # adv2,adv2_pred, adv2_mask, mask = optimizer.DI_PGD_Attack_di(img_source,logo_path,seed,t)
        # iwvb_white_psnr, iwvb_white_ssim, iwvb_white_mse, iwvb_white_rmse, iwvb_white_rmse_w_w = fit_fun.get_index(adv2, adv2_pred)
        # print("IWV_back: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(iwvb_white_psnr, iwvb_white_ssim, iwvb_white_mse, iwvb_white_rmse, iwvb_white_rmse_w_w))
        # total_psnr_iwvb_white += iwvb_white_psnr
        # total_ssim_iwvb_white += iwvb_white_ssim
        # total_mse_iwvb_white += iwvb_white_mse
        # total_rmse_iwvb_white += iwvb_white_rmse
        # total_rmse_w_w_iwvb_white += iwvb_white_rmse_w_w

        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_pgd_mwam(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.IWV(img_source,logo_path,seed)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_m(img_source,logo_path,seed,t)
        # TI
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_ti(img_source,logo_path,seed,t)
        # DI
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_di(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_di_simple(img_source,logo_path,seed,t)
        # DI-TI
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_di_ti(img_source,logo_path,seed,t)
        # MWAM-DI
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_di(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_di_nni(img_source,logo_path,seed,t,Lambda,Loss_rate)
        # MWAM-TI
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_t(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_t_nni(img_source,logo_path,seed,t,Lambda,Loss_rate)
        # MWAM-DI-TI
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_ti_di(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_ti_di_nni(img_source,logo_path,seed,t,Lambda,Loss_rate)
        # MMARK
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_nni(img_source,logo_path,seed,t,Lambda,Loss_rate) 
        adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_ti_di(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_w_without_attack(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_mmark_k(img_source,logo_path,seed,t)
        # adv3,adv3_pred, adv3_mask, mask = optimizer.DI_PGD_Attack_w(img_source,logo_path,seed)
        dipgd_white_psnr, dipgd_white_ssim, dipgd_white_mse, dipgd_white_rmse, dipgd_white_rmse_w_w = fit_fun.get_index(adv3, adv3_pred)
        print("DI_PGD: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(dipgd_white_psnr, dipgd_white_ssim, dipgd_white_mse, dipgd_white_rmse, dipgd_white_rmse_w_w))
        total_psnr_di_pgd_white += dipgd_white_psnr
        total_ssim_di_pgd_white += dipgd_white_ssim
        total_mse_di_pgd_white += dipgd_white_mse
        total_rmse_di_pgd_white += dipgd_white_rmse
        total_rmse_w_w_di_pgd_white += dipgd_white_rmse_w_w

        # 调用类对象，返回热力图list
        # 白盒干净图，直接去
        # print("iwv-白盒结果")
        # grayscale_cam = cam(input_tensor=adv3)
        # # 取出list中的图（只有一张就只取出第一个）
        # grayscale_cam = grayscale_cam[0, :]
        # # 堆叠两个图，并做一下预处理（无大小缩放）
        # # 如果要保存则得看一下格式

        # mid_img = np.array(mid_img, dtype=np.uint8)
        # visualization = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam,
        #                                 use_rgb=True)
        # im = Image.fromarray(visualization)
        # im.save("example-Ti-grad.jpeg")

        # # 算IOU
        # iou_mask_1 = cam_mask[0]
        # iou_mask_2 = grayscale_cam
        # iou_mask_2[iou_mask_2 > board] = 1
        # iou_mask_2[board >= iou_mask_2] = 0
        # clean_white_iou = IOU(iou_mask_1, iou_mask_2)
        # total_iou_mmark_white += clean_white_iou 
        # print("mmark-白盒IOU: %s"%clean_white_iou)

        # ===================
        # jpeg压缩
        clean_tensor = wm.clone().detach().cpu()
        # 反归一化
        # input_tensor = unnormalize(input_tensor)
        # 去掉批次维度
        clean_tensor = clean_tensor.squeeze()
        # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        clean_tensor = clean_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # 转成pillow
        im_adv1 = Image.fromarray(clean_tensor)
        im_adv1.save('./res/mid/nni-2-2/mid_clean.jpg', quality=compress)

        clean_J = Image.open('./res/mid/nni-2-2/mid_clean.jpg')
        clean_source = transform_norm(clean_J)

        clean_mid = torch.unsqueeze(clean_source.cuda(), 0)


        # =======================
        # 高斯
        clean_tensor = wm.clone().detach()
        clean_mid =  transform_gausianblur(clean_tensor)

        # ==========================
        # 干净加水印图
        # adv3_pred_tensor = adv3_pred.clone().detach().cpu()
        # # 反归一化
        # # input_tensor = unnormalize(input_tensor)
        # # 去掉批次维度
        # adv3_pred_tensor = adv3_pred_tensor.squeeze()
        # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
        # adv3_pred_tensor = adv3_pred_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
        # # 转成pillow
        # im_adv3_pred = Image.fromarray(adv3_pred_tensor)
        # # # im_adv3_pred.save(os.path.join("./",'ti-remove-white.jpg'))


        # adv4, adv4_pred, adv4_mask, mask = optimizer.DI_PGD_Attack_ga_mmask(img_source, logo_path, seed, bestpop, dimen)
        # psnr_ga_white, ssim_ga_white, mse_ga_white, rmse_ga_white, rmse_w_w_ga_white = fit_fun.get_index(adv4, adv4_pred)
        # print("GA: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(psnr_ga_white, ssim_ga_white, mse_ga_white, rmse_ga_white, rmse_w_w_ga_white))
        # total_psnr_ga_white += psnr_ga_white
        # total_ssim_ga_white += ssim_ga_white
        # total_mse_ga_white += mse_ga_white
        # total_rmse_ga_white += rmse_ga_white
        # total_rmse_w_w_ga_white += rmse_w_w_ga_white

        with torch.no_grad():
            print("Black box attack :")
            # Clean:
            clean_pred_black, clean_pred_watermark = optimizer_test.Clean_with_img(clean_mid)
            clean_black_psnr, clean_black_ssim, clean_black_mse, clean_black_rmse, clean_black_rmse_w_w = fit_fun.get_index(clean_mid, clean_pred_black)
            print("Clean: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(clean_black_psnr, clean_black_ssim, clean_black_mse, clean_black_rmse, clean_black_rmse_w_w))
            total_psnr_clean_black += clean_black_psnr
            total_ssim_clean_black += clean_black_ssim
            total_mse_clean_black += clean_black_mse
            total_rmse_clean_black += clean_black_rmse
            total_rmse_w_w_clean_black += clean_black_rmse_w_w

            # # 干净加水印图
            # clean_pred_black_tensor = clean_pred_black.clone().detach().cpu()
            # # 反归一化
            # # input_tensor = unnormalize(input_tensor)
            # # 去掉批次维度
            # clean_pred_black_tensor = clean_pred_black_tensor.squeeze()
            # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
            # clean_pred_black_tensor = clean_pred_black_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
            # # 转成pillow
            # im_clean_black_pred = Image.fromarray(clean_pred_black_tensor)
            # im_clean_black_pred.save(os.path.join("./res/gradcam/SplitNet-black/clean/remove",'clean-remove-black-%s.jpg'%t))

            # IWV:
            adv1_pred_black, adv1_pred_watermark = optimizer_test.Clean_with_img(adv1_mid)
            iwv_black_psnr, iwv_black_ssim, iwv_black_mse, iwv_black_rmse, iwv_black_rmse_w_w = fit_fun.get_index(adv1_mid, adv1_pred_black)
            print("IWV: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(iwv_black_psnr, iwv_black_ssim, iwv_black_mse, iwv_black_rmse, iwv_black_rmse_w_w))
            total_psnr_iwv_black += iwv_black_psnr
            total_ssim_iwv_black += iwv_black_ssim
            total_mse_iwv_black += iwv_black_mse
            total_rmse_iwv_black += iwv_black_rmse
            total_rmse_w_w_iwv_black += iwv_black_rmse_w_w

            # 干净加水印图
            # adv1_pred_black_tensor = adv1_pred_black.clone().detach().cpu()
            # # 反归一化
            # # input_tensor = unnormalize(input_tensor)
            # # 去掉批次维度
            # adv1_pred_black_tensor = adv1_pred_black_tensor.squeeze()
            # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
            # adv1_pred_black_tensor = adv1_pred_black_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
            # # 转成pillow
            # im_adv1_black_pred = Image.fromarray(adv1_pred_black_tensor)
            # im_adv1_black_pred.save(os.path.join("./",'di-remove-black.jpg'))

            # IWV_back:
            # adv2_pred_black, adv2_pred_watermark = optimizer_test.Clean_with_img(adv2)
            # iwvb_black_psnr, iwvb_black_ssim, iwvb_black_mse, iwvb_black_rmse, iwvb_black_rmse_w_w = fit_fun.get_index(adv2, adv2_pred_black)
            # print("IWV_back: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(iwvb_black_psnr, iwvb_black_ssim, iwvb_black_mse, iwvb_black_rmse, iwvb_black_rmse_w_w))
            # total_psnr_iwvb_black += iwvb_black_psnr
            # total_ssim_iwvb_black += iwvb_black_ssim
            # total_mse_iwvb_black += iwvb_black_mse
            # total_rmse_iwvb_black += iwvb_black_rmse
            # total_rmse_w_w_iwvb_black += iwvb_black_rmse_w_w


            # mmark
            adv3_pred_black, adv3_pred_watermark = optimizer_test.Clean_with_img(adv3_mid)
            dipgd_black_psnr, dipgd_black_ssim, dipgd_black_mse, dipgd_black_rmse, dipgd_black_rmse_w_w = fit_fun.get_index(adv3_mid, adv3_pred_black)
            print("DI_PGD_Attack: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(dipgd_black_psnr, dipgd_black_ssim, dipgd_black_mse, dipgd_black_rmse, dipgd_black_rmse_w_w))
            total_psnr_di_pgd_black += dipgd_black_psnr
            total_ssim_di_pgd_black += dipgd_black_ssim
            total_mse_di_pgd_black += dipgd_black_mse
            total_rmse_di_pgd_black += dipgd_black_rmse
            total_rmse_w_w_di_pgd_black += dipgd_black_rmse_w_w
            # currres = test_acc/t
            # nni.report_intermediate_result(currres)
            # 干净加水印图
            # adv3_pred_black_tensor = adv3_pred_black.clone().detach().cpu()
            # # 反归一化
            # # input_tensor = unnormalize(input_tensor)
            # # 去掉批次维度
            # adv3_pred_black_tensor = adv3_pred_black_tensor.squeeze()
            # # 从[0,1]转化为[0,255]，再从CHW转为HWC，最后转为numpy
            # adv3_pred_black_tensor = adv3_pred_black_tensor.mul_(255).add_(0.5).clamp_(0, 255).permute(1, 2, 0).type(torch.uint8).numpy()
            # # 转成pillow
            # im_adv3_pred_black = Image.fromarray(adv3_pred_black_tensor)
            # # im_adv3_pred_black.save(os.path.join("./",'ti-remove-black-%s.jpg'))

            # if iwv_black_rmse_w_w - dipgd_black_rmse_w_w > 40 and clean_black_rmse_w_w - clean_white_rmse_w_w > -10:
            # if t==79 or t==299 or t==506 or t==679 or t==807 or t==935 or t==1348 or t==2004 or t==2684 or t==2896 or t==2904 or t==3151 or t==3366 or t==3447 or t==3583 or t==3610 or t==3860 or t==3897 or t==3970 or t==3976 or t==3993 or t==4178 or t==4257 or t==4392 or t==4588 or t==4774 or t==4822 or t==4720 or t==4928 or t==5000:
            # # #     print("save img for number %s"%t)
            #     # im_clean.save(os.path.join("./res/cvpr/appendix",'%s-clean-watermark-white.jpg'%t))
            #     # mask_ori.save(os.path.join("./res/cvpr/appendix",'%s-clean-mask-white.jpg'%t))
            #     # im_clean_pred.save(os.path.join("./res/cvpr/appendix",'%s-clean-remove-white.jpg'%t))
            #     # im_adv1.save(os.path.join("./res/cvpr/wm",'di-mmark-watermark-white-%s.jpg'%t))
            #     im_adv1_pred.save(os.path.join("./res/cvpr/appendix",'%s-iwv-remove-white.jpg'%t))
            # #     im_adv3.save(os.path.join("./res/cvpr/wm",'ti-mmark-watermark-white-%s.jpg'%t))
            #     # im_adv3_pred.save(os.path.join("./res/cvpr/appendix",'%s-mmark-remove-white.jpg'%t))
            #     # im_clean_black_pred.save(os.path.join("./res/cvpr/appendix",'%s-clean-remove-black.jpg'%t))
            #     im_adv1_black_pred.save(os.path.join("./res/cvpr/appendix",'%s-iwv-remove-black.jpg'%t))
                # im_adv3_pred_black.save(os.path.join("./res/cvpr/appendix",'%s-mmark-remove-black.jpg'%t))
        
        # 在有grad的情况下，计算各个cam和MIOU
        # 黑盒
        print("clean-黑盒结果")
        grayscale_cam_adv = cam_adv_black(input_tensor=clean_cam_tensor)
        # # 取出list中的图（只有一张就只取出第一个）
        # grayscale_cam_adv = grayscale_cam_adv[0, :]
        # # 堆叠两个图，并做一下预处理（无大小缩放）
        # # 如果要保存则得看一下格式
        # visualization_adv = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam_adv,
        #                                 use_rgb=True)
        # # plt.imshow(visualization)
        # # plt.show()
        # # print(visualization_adv.shape)
        # im_adv = Image.fromarray(visualization_adv)
        # # im_adv.save("example-clean-black-grad.jpg")

        # # 算IOU
        # iou_mask_1 = cam_mask[0]
        # iou_mask_2 = grayscale_cam_adv
        # iou_mask_2[iou_mask_2 > board] = 1
        # iou_mask_2[board >= iou_mask_2] = 0
        # clean_white_iou = IOU(iou_mask_1, iou_mask_2)
        # total_iou_clean_black += clean_white_iou
        # print("clean-黑盒IOU: %s"%clean_white_iou)
        

        # print("iwv-黑盒结果")
        # grayscale_cam_adv = cam_adv_black(input_tensor=adv1)
        # # 取出list中的图（只有一张就只取出第一个）
        # grayscale_cam_adv = grayscale_cam_adv[0, :]
        # # 堆叠两个图，并做一下预处理（无大小缩放）
        # # 如果要保存则得看一下格式
        # visualization_adv = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam_adv,
        #                                 use_rgb=True)
        # # plt.imshow(visualization)
        # # plt.show()
        # # print(visualization_adv.shape)
        # im_adv = Image.fromarray(visualization_adv)
        # im_adv.save("example-di-black-grad.jpg")

        # # 算IOU
        # iou_mask_1 = cam_mask[0]
        # iou_mask_2 = grayscale_cam_adv
        # iou_mask_2[iou_mask_2 > board] = 1
        # iou_mask_2[board >= iou_mask_2] = 0
        # clean_white_iou = IOU(iou_mask_1, iou_mask_2)
        # total_iou_iwv_black += clean_white_iou
        # print("iwv-黑盒IOU: %s"%clean_white_iou)

        # print("mmark-黑盒结果")
        # grayscale_cam_adv = cam_adv_black(input_tensor=adv3)
        # # 取出list中的图（只有一张就只取出第一个）
        # grayscale_cam_adv = grayscale_cam_adv[0, :]
        # # 堆叠两个图，并做一下预处理（无大小缩放）
        # # 如果要保存则得看一下格式
        # # print(grayscale_cam_adv.shape)
        # visualization_adv = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam_adv,
        #                                 use_rgb=True)
        # plt.imshow(visualization)
        # plt.show()
        # print(visualization_adv.shape)
        # im_adv = Image.fromarray(visualization_adv)
        # im_adv.save("example-mark-black.jpg")

        # iou_mask_2[iou_mask_2 > board] = 0

        # visualization_adv = show_cam_on_image(mid_img.astype(dtype=np.float32) / 255.,
        #                                 grayscale_cam_adv,
        #                                 use_rgb=True)
        # plt.imshow(visualization)
        # plt.show()
        # print(visualization_adv.shape)
        # im_adv = Image.fromarray(visualization_adv)
        # im_adv.save("example-mmark-black-cut.jpg")


        # # 算IOU
        # iou_mask_1 = cam_mask[0]
        # iou_mask_2 = grayscale_cam_adv
        # iou_mask_2[iou_mask_2 > board] = 1
        # iou_mask_2[board >= iou_mask_2] = 0
        # clean_white_iou = IOU(iou_mask_1, iou_mask_2)
        # total_iou_mmark_black += clean_white_iou
        # print("mmark-黑盒IOU: %s"%clean_white_iou)

        # print(sdddddd)


        # adv4_imrefine_test, adv4_mask_test = optimizer_test.Clean_with_img(adv4)
        # psnr_ga_black, ssim_ga_black, mse_ga_black, rmse_ga_black, rmse_w_w_ga_black = fit_fun.get_index(adv4, adv4_imrefine_test)
        # print("GA: PSNR: %s SSIM: %s MSE: %s RMSE: %s RMSE_w: %s"%(psnr_ga_black, ssim_ga_black, mse_ga_black, rmse_ga_black, rmse_w_w_ga_black))
        # total_psnr_ga_black += psnr_ga_black
        # total_ssim_ga_black += ssim_ga_black
        # total_mse_ga_black += mse_ga_black
        # total_rmse_ga_black += rmse_ga_black
        # total_rmse_w_w_ga_black += rmse_w_w_ga_black

        print("Current: %s"%t)
        print("white")
        print(total_rmse_w_w_clean_white)
        print(total_rmse_w_w_iwv_white)
        print(total_rmse_w_w_di_pgd_white)
        print("black")
        print(total_rmse_w_w_clean_black)
        print(total_rmse_w_w_iwv_black)
        print(total_rmse_w_w_di_pgd_black)




    print()
    print("total result for %s images"%args.num_img)
    print("white box attack:")
    total_psnr_clean_white = total_psnr_clean_white / args.num_img
    total_ssim_clean_white = total_ssim_clean_white / args.num_img
    total_mse_clean_white = total_mse_clean_white / args.num_img
    total_rmse_clean_white = total_rmse_clean_white / args.num_img
    total_rmse_w_w_clean_white = total_rmse_w_w_clean_white / args.num_img
    print("clean result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_clean_white, total_ssim_clean_white, total_mse_clean_white, total_rmse_clean_white, total_rmse_w_w_clean_white))
        
    total_psnr_iwv_white = total_psnr_iwv_white  / args.num_img
    total_ssim_iwv_white = total_ssim_iwv_white / args.num_img
    total_mse_iwv_white = total_mse_iwv_white / args.num_img
    total_rmse_iwv_white = total_rmse_iwv_white / args.num_img
    total_rmse_w_w_iwv_white = total_rmse_w_w_iwv_white / args.num_img
    print("DI result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_iwv_white, total_ssim_iwv_white, total_mse_iwv_white, total_rmse_iwv_white, total_rmse_w_w_iwv_white))

    total_psnr_iwvb_white = total_psnr_iwvb_white  / args.num_img
    total_ssim_iwvb_white = total_ssim_iwvb_white / args.num_img
    total_mse_iwvb_white = total_mse_iwvb_white / args.num_img
    total_rmse_iwvb_white = total_rmse_iwvb_white / args.num_img
    total_rmse_w_w_iwvb_white = total_rmse_w_w_iwvb_white / args.num_img
    print("iwv_back result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_iwvb_white, total_ssim_iwvb_white, total_mse_iwvb_white, total_rmse_iwvb_white, total_rmse_w_w_iwvb_white))

    total_psnr_di_pgd_white = total_psnr_di_pgd_white / args.num_img
    total_ssim_di_pgd_white = total_ssim_di_pgd_white / args.num_img
    total_mse_di_pgd_white = total_mse_di_pgd_white / args.num_img
    total_rmse_di_pgd_white = total_rmse_di_pgd_white / args.num_img
    total_rmse_w_w_di_pgd_white = total_rmse_w_w_di_pgd_white / args.num_img
    print("TI result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_di_pgd_white, total_ssim_di_pgd_white, total_mse_di_pgd_white, total_rmse_di_pgd_white, total_rmse_w_w_di_pgd_white))

    # total_psnr_ga_white = total_psnr_ga_white / args.num_img
    # total_ssim_ga_white = total_ssim_ga_white / args.num_img
    # total_mse_ga_white = total_mse_ga_white / args.num_img
    # total_rmse_ga_white = total_rmse_ga_white / args.num_img
    # total_rmse_w_w_ga_white = total_rmse_w_w_ga_white / args.num_img
    # print("RL result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_ga_white, total_ssim_ga_white, total_mse_ga_white, total_rmse_ga_white, total_rmse_w_w_ga_white))

    print()
    print("black box attack:")
    total_psnr_clean_black = total_psnr_clean_black / args.num_img
    total_ssim_clean_black = total_ssim_clean_black / args.num_img
    total_mse_clean_black = total_mse_clean_black / args.num_img
    total_rmse_clean_black = total_rmse_clean_black / args.num_img
    total_rmse_w_w_clean_black = total_rmse_w_w_clean_black / args.num_img
    print("clean result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_clean_black, total_ssim_clean_black, total_mse_clean_black, total_rmse_clean_black, total_rmse_w_w_clean_black))

    total_psnr_iwv_black = total_psnr_iwv_black / args.num_img
    total_ssim_iwv_black = total_ssim_iwv_black / args.num_img
    total_mse_iwv_black = total_mse_iwv_black / args.num_img
    total_rmse_iwv_black = total_rmse_iwv_black / args.num_img
    total_rmse_w_w_iwv_black = total_rmse_w_w_iwv_black / args.num_img
    print("iwv result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_iwv_black, total_ssim_iwv_black, total_mse_iwv_black, total_rmse_iwv_black, total_rmse_w_w_iwv_black))

    total_psnr_iwvb_black = total_psnr_iwvb_black / args.num_img
    total_ssim_iwvb_black = total_ssim_iwvb_black / args.num_img
    total_mse_iwvb_black = total_mse_iwvb_black / args.num_img
    total_rmse_iwvb_black = total_rmse_iwvb_black / args.num_img
    total_rmse_w_w_iwvb_black = total_rmse_w_w_iwvb_black / args.num_img
    print("iwv_back result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_iwvb_black, total_ssim_iwvb_black, total_mse_iwvb_black, total_rmse_iwvb_black, total_rmse_w_w_iwvb_black))

    total_psnr_di_pgd_black = total_psnr_di_pgd_black / args.num_img
    total_ssim_di_pgd_black = total_ssim_di_pgd_black / args.num_img
    total_mse_di_pgd_black = total_mse_di_pgd_black / args.num_img
    total_rmse_di_pgd_black = total_rmse_di_pgd_black / args.num_img
    total_rmse_w_w_di_pgd_black = total_rmse_w_w_di_pgd_black / args.num_img
    print("di_pgd result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_di_pgd_black, total_ssim_di_pgd_black, total_mse_di_pgd_black, total_rmse_di_pgd_black, total_rmse_w_w_di_pgd_black))

    print("total_rmse_w_w_di_pgd_black")
    # print(type(total_rmse_w_w_di_pgd_black))
    nni.report_final_result(total_rmse_w_w_di_pgd_black.item())

    # total_psnr_ga_black = total_psnr_ga_black / args.num_img
    # total_ssim_ga_black = total_ssim_ga_black / args.num_img
    # total_mse_ga_black = total_mse_ga_black / args.num_img
    # total_rmse_ga_black = total_rmse_ga_black / args.num_img
    # total_rmse_w_w_ga_black = total_rmse_w_w_ga_black / args.num_img
    # print("RL result PSNR:%s SSIM:%s MSE:%s RMSE:%s RMSE_w:%s"%(total_psnr_ga_black, total_ssim_ga_black, total_mse_ga_black, total_rmse_ga_black, total_rmse_w_w_ga_black))

    print()
    print("Result of IOU:")
    total_iou_clean_white = total_iou_clean_white / args.num_img 
    total_iou_iwv_white = total_iou_iwv_white / args.num_img 
    total_iou_mmark_white = total_iou_mmark_white / args.num_img 

    total_iou_clean_black = total_iou_clean_black / args.num_img 
    total_iou_iwv_black = total_iou_iwv_black / args.num_img 
    total_iou_mmark_black = total_iou_mmark_black / args.num_img 
    # mid_gap = total_iou_mmark_black-total_iou_iwv_black
    # nni.report_final_result(mid_gap)
    print("White Box attack:")
    print("clean result PSNR:%s"%total_iou_clean_white)
    print("iwv result PSNR:%s"%total_iou_iwv_white)
    print("mmark result:%s"%total_iou_mmark_white)
    print()
    print("black box attack:")
    print("clean result PSNR:%s"%total_iou_clean_black)
    print("iwv result PSNR:%s"%total_iou_iwv_black)
    print("mmark result:%s"%total_iou_mmark_black)


if __name__ == '__main__':

    argparser = argparse.ArgumentParser()
    # WDNet
    argparser.add_argument('--model', type=str, help='Watermark Removal Network (WDNet,SplitNet,BVMR)', default='WDNet')
    argparser.add_argument('--load_path', type=str,default='./WDNet_G.pkl')
    argparser.add_argument('--image_path', type=str,default='./datasets/CLWD/test/Watermark_free_image/')
    argparser.add_argument('--logo_path', type=str,default='./datasets/CLWD/watermark_logo/train_color/')
    argparser.add_argument('--epsilon', type=int, help='the bound of perturbation', default=8)
    argparser.add_argument('--start_epsilon', type=int, help='the bound of random noise', default=8)
    argparser.add_argument('--step_alpha', type=int, help='step size', default=2)
    argparser.add_argument('--seed', type=int, help='random seed', default=160)
    argparser.add_argument('--num_img', type=int, help='imgsz', default=20)
    argparser.add_argument('--attack_iter', type=int, default=50)
    argparser.add_argument('--save_path', type=str,default='./res/visualization/')
    argparser.add_argument('--black_model', type=str, help='Watermark Removal Network (WDNet,SplitNet,BVMR)', default='SplitNet')

    args = argparser.parse_args()
    main()
