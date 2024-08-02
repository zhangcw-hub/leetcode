import  argparse
from utils import *
from model.WDNet_fma import *
from model.BVMR_fma import *
from model.SplitNet_fma import *
from model.SLBR_fma import *

from tqdm import tqdm
import os
import fma_env_grad as fma_env
from generate_wm import generate_watermark,generate_watermark_ori,generate_normal_watermark_ori
import pytorch_ssim_change as pytorch_ssim
from psnr_and_ssim import psnrloss,ssim,rmse,mse,mse_np,mse_w_w
from options import Options
# import nni

def main():
    os.environ["CUDA_VISIBLE_DEVICES"] = "2"
    mean = (0.0, 0.0, 0.0)
    std = (1.0, 1.0, 1.0)
    mu = torch.tensor(mean).view(3, 1, 1).cuda()#view()的作用相当于numpy中的reshape，重新定义矩阵的形状。
    std = torch.tensor(std).view(3, 1, 1).cuda()

    upper_limit = ((1 - mu) / std)
    lower_limit = ((0 - mu) / std)

    epsilon = (args.epsilon / 255.) / std
    start_epsilon = (args.start_epsilon / 255.) / std
    step_alpha = (args.step_alpha / 255.) / std

    np.random.seed(args.seed)

    #if args.white_box_model == 'WDNet':
    model = generator(3, 3)
    model.load_state_dict(torch.load(os.path.join(args.load_path), map_location='cpu'))
    model.eval()
    model.cuda()
    optimizer = WDNet_FMA(model,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit,None)
    # end_points=['inc','x_down1','x_down2','x_down3','x_down4','x_up1','x_up2','x_up3',
    # 'x_up4','x_post_process_1','x_post_process_2','x_post_process_3','x_post_process_4']
    end_points=['inc','x_down1','x_down2','x_down3','x_down4','x_up1','x_up2','x_up3','x_up4','x_post_process_1','x_post_process_2','x_post_process_3','x_post_process_4']
    fia_end_points=['inc','x_down1','x_down2','x_down3','x_down4','x_up1','x_up2','x_up3','x_up4','x_post_process_1','x_post_process_2','x_post_process_3','x_post_process_4']
    #黑盒要攻击的模型
    black_box_model_list=args.black_box_model_list
    black_box_model_list=black_box_model_list.split("|")
    black_box_model_op_dict={}
    # 加载黑盒模型参数
    #'SplitNet' in black_box_model_list:
    model_test = models.__dict__['vvv4n']().cuda()
    model_test.load_state_dict(torch.load('./model_parameter/wv/SplitNet_checkpoint.pth.tar')['state_dict'])
    model_test.eval()
    black_box_optimizer = SplitNet_FMA(model_test, args, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit,None)
    black_box_model_op_dict['SplitNet']=black_box_optimizer
    #optimizer.Clean_with_img()

    # else:
    #     EOFError

    #transforms.ToTensor()函数的作用是将原始的PILImage格式或者numpy.array格式的
    # 数据格式化为可被pytorch快速处理的张量类型。
    transform_norm = transforms.Compose([transforms.ToTensor()])

    # print(str(fma_metrics_dict))

    for t in tqdm(range(args.num_img)):
        t += 1
        logo_index = np.random.randint(1, 161)
        imageJ_path = os.path.join(args.image_path ,'%s.jpg' % (t))
        logo_path = os.path.join(args.logo_path ,'%s.png' % (logo_index))
        #print(t," image:",t," logo_index:",logo_index)

        img_J = Image.open(imageJ_path)
        img_source = transform_norm(img_J)
        img_source = torch.unsqueeze(img_source.cuda(), 0)

        # # 初始化扰动
        seed = np.random.randint(0, 1000)

        ##################baseline#####################################
        env = fma_env.WatermarkEnv(args, img_source, logo_path, optimizer, seed,black_box_model_list, black_box_model_op_dict)
        ###---baseline
        metrics_dict =env.get_baseline_res(model,model_test,optimizer,black_box_optimizer,t)
        ###---baseline
        
        # for end_point in end_points:
        #     #fca
        #     fma_adv,fma_adv_pred,fma_adv_mask = optimizer.FMA(img_source,logo_path,seed,end_point,end_points)

        #     fma_adv1_white_box_show = img_show(fma_adv,fma_adv_pred,fma_adv_mask,  config='FMA')

        #     all_images = [fma_adv1_white_box_show]
        #     all_images_show = all_image_concat(all_images)
        #     res_save_path=args.res_save_path+'/'+args.white_box_model
        #     res_save_path=res_save_path+'/'+args.res_save_specific_path
        #     if not os.path.exists(res_save_path):
        #         os.makedirs(res_save_path)
        #     all_images_show.save(os.path.join(res_save_path,'%s-white-fma-box-atk-%s-%s.jpg')%(t,args.white_box_model,end_point))

        #     fma_adv_pred_black, fma_adv1_mask_black=black_box_optimizer.Clean_with_img(fma_adv)

if __name__ == '__main__':

    argparser = argparse.ArgumentParser()
    argparser.add_argument('--white_box_model', type=str, help='Watermark Removal Network (WDNet,SplitNet,BVMR,SLBR)', default='WDNet')
    argparser.add_argument('--black_box_model_list', type=str, help='Watermark Removal Network (WDNet,SplitNet,BVMR,SLBR)', default='BVMR')
    argparser.add_argument('--load_path', type=str,default='./model_parameter/wv/WDNet_G.pkl')
    argparser.add_argument('--image_path', type=str,default='./dataset/CLWD/test/Watermark_free_image/')
    argparser.add_argument('--logo_path', type=str,default='./dataset/CLWD/watermark_logo/train_color')
    argparser.add_argument('--epsilon', type=int, help='the bound of perturbation', default=8)##ab
    argparser.add_argument('--start_epsilon', type=int, help='the bound of random noise', default=8)
    argparser.add_argument('--step_alpha', type=int, help='step size', default=2)
    argparser.add_argument('--seed', type=int, help='random seed', default=160)
    argparser.add_argument('--num_img', type=int, help='imgsz', default=100)
    argparser.add_argument('--attack_iter', type=int, default=6)#ab
    argparser.add_argument('--save_path', type=str,default='./visualization/WDNet/')
    argparser.add_argument('--res_save_path', type=str,default='./res/fma')
    argparser.add_argument('--res_save_specific_path', type=str,default='slbr_Single_cos_output_iter6')
    #nohup python FCM_attack_grad_1.py > logs_test/sp_grad.log 2>&1 &
    args = argparser.parse_args()
    main()