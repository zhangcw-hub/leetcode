import  argparse
from utils import *
from model.WDNet_fma import *
from model.BVMR_fma import *
from model.SplitNet_fma import *
from model.SLBR_fma import *

from tqdm import tqdm
import os
import fma_env
from generate_wm import generate_watermark,generate_watermark_ori,generate_normal_watermark_ori
import pytorch_ssim_change as pytorch_ssim
from psnr_and_ssim import psnrloss,ssim,rmse,mse,mse_np,mse_w_w
from options import Options
# import nni

def main():
    os.environ["CUDA_VISIBLE_DEVICES"] = "0"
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

    if args.white_box_model == 'WDNet':
        model = generator(3, 3)
        model.load_state_dict(torch.load(os.path.join(args.load_path), map_location='cpu'))
        model.eval()
        model.cuda()
        optimizer = WDNet_FMA(model,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit,None)
        # end_points=['inc','x_down1','x_down2','x_down3','x_down4','x_up1','x_up2','x_up3',
        # 'x_up4','x_post_process_1','x_post_process_2','x_post_process_3','x_post_process_4']
        end_points=['inc','x_down1','x_down2','x_down3','x_down4','x_up1','x_up2','x_up3','x_up4','x_post_process_1','x_post_process_2','x_post_process_3','x_post_process_4']
        fia_end_points=['inc','x_down1','x_down2','x_down3','x_down4','x_up1','x_up2','x_up3','x_up4','x_post_process_1','x_post_process_2','x_post_process_3','x_post_process_4']
    elif args.white_box_model == 'BVMR':
        _opt = load_globals('./model_parameter/wv', {}, override=False)
        _device = torch.device('cuda')
        model = init_nets(_opt, './model_parameter/wv', _device, 11).eval()
        optimizer = BVMR_FMA(model,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit,None)
        # end_points=["p1_image_code","p1_before_pool","p2_image_decoder_fm","p2_mask_decoder_fm","p2_vm_decoder_fm",
        #             "before_pool_0","before_pool_1","before_pool_2","before_pool_3","before_pool_4"]
        end_points=["p1_image_code","p2_image_decoder_fm","p2_mask_decoder_fm","p2_vm_decoder_fm",
                    "x"]
        fia_end_points=["x"]            
    elif args.white_box_model == 'SplitNet':
        model = models.__dict__['vvv4n']().cuda()
        model.load_state_dict(torch.load('./model_parameter/wv/SplitNet_checkpoint.pth.tar')['state_dict'])
        model.eval()
        optimizer = SplitNet_FMA(model, args, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit,None)
        # end_points=["p1_image_code","p1_before_pool","p2_im","p2_mask","p2_vm","p3_coarser","p4_vm_decoded",
        #             "before_pool_0","before_pool_1","before_pool_2","before_pool_3","before_pool_4"]
        end_points=["p1_image_code","p2_im","p2_mask","p2_vm","p3_coarser","p4_vm_decoded",
                    "before_pool_0","before_pool_1","before_pool_2","before_pool_3","before_pool_4"]
        fia_end_points=["before_pool_0","before_pool_1","before_pool_2","before_pool_3","before_pool_4"]
    elif args.white_box_model == 'SLBR':
        argsSlbrParser=Options().init(argparse.ArgumentParser(description='WaterMark Removal'))
        argsSlbr = argsSlbrParser.parse_args()
        Machine = slbrModels.__dict__['slbr'](args=argsSlbr)
        model = Machine
        model.model.eval()
        optimizer = SLBR_FMA(model, argsSlbr, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit,None)
        end_points=["image_code","im","mask_0","mask_1","mask_2","mask_x","before_pool_0","before_pool_1","before_pool_2"]
        fia_end_points=["mask_x","before_pool_0","before_pool_1","before_pool_2"]
    #黑盒要攻击的模型
    black_box_model_list=args.black_box_model_list
    black_box_model_list=black_box_model_list.split("|")
    black_box_model_op_dict={}
    # 加载黑盒模型参数
    if 'WDNet' in black_box_model_list:
        model_test = generator(3, 3)
        model_test.load_state_dict(torch.load(os.path.join(args.load_path), map_location='cpu'))
        model_test.eval()
        model_test.cuda()
        black_box_optimizer = WDNet_FMA(model_test,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit,None)
        black_box_model_op_dict['WDNet']=black_box_optimizer
    if 'BVMR' in black_box_model_list:
        _opt_test = load_globals('./model_parameter/wv', {}, override=False)
        _device_test = torch.device('cuda')
        model_test = init_nets(_opt_test, './model_parameter/wv', _device_test, 11).eval()
        black_box_optimizer = BVMR_FMA(model_test,args,epsilon,start_epsilon,step_alpha,upper_limit,lower_limit,None)
        black_box_model_op_dict['BVMR']=black_box_optimizer
    if 'SplitNet' in black_box_model_list:
        model_test = models.__dict__['vvv4n']().cuda()
        model_test.load_state_dict(torch.load('./model_parameter/wv/SplitNet_checkpoint.pth.tar')['state_dict'])
        model_test.eval()
        black_box_optimizer = SplitNet_FMA(model_test, args, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit,None)
        black_box_model_op_dict['SplitNet']=black_box_optimizer
    if 'SLBR' in black_box_model_list:
        argsSlbrParser=Options().init(argparse.ArgumentParser(description='WaterMark Removal'))
        argsSlbr = argsSlbrParser.parse_args()
        Machine = slbrModels.__dict__['slbr'](datasets=None,args=argsSlbr)
        model_test = Machine
        model_test.model.eval()
        black_box_optimizer = SLBR_FMA(model_test, argsSlbr, epsilon, start_epsilon, step_alpha, upper_limit, lower_limit,None)
        black_box_model_op_dict['SLBR']=black_box_optimizer
    #optimizer.Clean_with_img()

    # else:
    #     EOFError

    #transforms.ToTensor()函数的作用是将原始的PILImage格式或者numpy.array格式的
    # 数据格式化为可被pytorch快速处理的张量类型。
    transform_norm = transforms.Compose([transforms.ToTensor()])

    #计算整体metrics
    overall_metrics_dict={}
    fma_metrics_dict={}
    fia_metrics_dict={}
    naa_metrics_dict={}
    baseline_metrics_list=["clean_total_psnr_white","clean_total_ssim_white","clean_total_mse_white","clean_total_rmse_white","clean_total_rmse_w_w_white",
                            "rn_total_psnr_white","rn_total_ssim_white","rn_total_mse_white","rn_total_rmse_white","rn_total_rmse_w_w_white",
                            "iwv_total_psnr_white","iwv_total_ssim_white","iwv_total_mse_white","iwv_total_rmse_white","iwv_total_rmse_w_w_white"]
    baseline_black_metrics_list=["clean_total_psnr_black","clean_total_ssim_black","clean_total_mse_black","clean_total_rmse_black","clean_total_rmse_w_w_black",
                            "rn_total_psnr_black","rn_total_ssim_black","rn_total_mse_black","rn_total_rmse_black","rn_total_rmse_w_w_black",
                            "iwv_total_psnr_black","iwv_total_ssim_black","iwv_total_mse_black","iwv_total_rmse_black","iwv_total_rmse_w_w_black"]                        
    fma_metrics_list=["fma_total_psnr_white","fma_total_ssim_white","fma_total_mse_white","fma_total_rmse_white","fma_total_rmse_w_w_white"]
    fma_metrics_list_black=["fma_total_psnr_black","fma_total_ssim_black","fma_total_mse_black","fma_total_rmse_black","fma_total_rmse_w_w_black"]
    fia_metrics_list=["fia_total_psnr_white","fia_total_ssim_white","fia_total_mse_white","fia_total_rmse_white","fia_total_rmse_w_w_white"]
    fia_metrics_list_black=["fia_total_psnr_black","fia_total_ssim_black","fia_total_mse_black","fia_total_rmse_black","fia_total_rmse_w_w_black"]
    naa_metrics_list=["naa_total_psnr_white","naa_total_ssim_white","naa_total_mse_white","naa_total_rmse_white","naa_total_rmse_w_w_white"]
    naa_metrics_list_black=["naa_total_psnr_black","naa_total_ssim_black","naa_total_mse_black","naa_total_rmse_black","naa_total_rmse_w_w_black"]


    for metrics in baseline_metrics_list:
        overall_metrics_dict[metrics]=0  

    for metrics in baseline_black_metrics_list:
        for black_box_model in black_box_model_list:
            key=metrics+"_"+black_box_model
            overall_metrics_dict[key]=0    
    
    for end_point in end_points:
        for metrics in fma_metrics_list:
            key=end_point+"_"+metrics
            fma_metrics_dict[key]=0
        for black_box_model in black_box_model_list:
            for metrics in fma_metrics_list_black:
                key=end_point+"_"+metrics+"_"+black_box_model
                fma_metrics_dict[key]=0

    for fia_end_point in fia_end_points:
        for metrics in fia_metrics_list:
            key=fia_end_point+"_"+metrics
            fia_metrics_dict[key]=0
        for metrics in naa_metrics_list:
            key=fia_end_point+"_"+metrics
            naa_metrics_dict[key]=0
        for black_box_model in black_box_model_list:
            for metrics in naa_metrics_list_black:
                key=fia_end_point+"_"+metrics+"_"+black_box_model
                naa_metrics_dict[key]=0
            for metrics in fia_metrics_list_black:
                key=fia_end_point+"_"+metrics+"_"+black_box_model
                fia_metrics_dict[key]=0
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
        metrics_dict =env.get_baseline_res(t)
        for metrics in baseline_metrics_list:
            # tqdm.write(metrics)
            overall_metrics_dict[metrics]+= metrics_dict[metrics]
        for metrics in baseline_black_metrics_list:
            for black_box_model in black_box_model_list:
                key=metrics+"_"+black_box_model
                overall_metrics_dict[key]+= metrics_dict[key]    
        ###---baseline
        
        ###---fma
        for fia_end_point in fia_end_points:

            #fia
            #fia_adv,fia_adv_pred,fia_adv_mask = optimizer.FIA(img_source,logo_path,seed,fia_end_point,fia_end_points)
            #naa
            naa_adv,naa_adv_pred,naa_adv_mask = optimizer.NAA(img_source,logo_path,seed,fia_end_point,fia_end_points)
            #fca

            #fia_adv1_white_box_show = img_show(fia_adv,fia_adv_pred,fia_adv_mask,  config='FMA')
            naa_adv1_white_box_show = img_show(naa_adv,naa_adv_pred,naa_adv_mask,  config='FMA')

            all_images = [naa_adv1_white_box_show]
            all_images_show = all_image_concat(all_images)
            res_save_path=args.res_save_path+'/'+args.white_box_model
            res_save_path=res_save_path+'/'+args.res_save_specific_path
            if not os.path.exists(res_save_path):
                os.makedirs(res_save_path)
            all_images_show.save(os.path.join(res_save_path,'%s-white-fia-naa-box-atk-%s-%s.jpg')%(t,args.white_box_model,fia_end_point))

            #fia_white_psnr, fia_white_ssim, fia_white_mse, fia_white_rmse, fia_white_rmse_w_w =  env.get_index(fia_adv,fia_adv_pred)
            #psnr_key=fia_end_point+"_"+"fia_total_psnr_white"
            #ssim_key=fia_end_point+"_"+"fia_total_ssim_white"
            #mse_key=fia_end_point+"_"+"fia_total_mse_white"
            #rmse_key=fia_end_point+"_"+"fia_total_rmse_white"
            #rmse_w_w_key=fia_end_point+"_"+"fia_total_rmse_w_w_white"
            #fia_metrics_dict[psnr_key]+=fia_white_psnr
            #fia_metrics_dict[ssim_key]+=fia_white_ssim
            #fia_metrics_dict[mse_key]+=fia_white_mse
            #fia_metrics_dict[rmse_key]+=fia_white_rmse
            #fia_metrics_dict[rmse_w_w_key]+=fia_white_rmse_w_w

            naa_white_psnr, naa_white_ssim, naa_white_mse, naa_white_rmse, naa_white_rmse_w_w =  env.get_index(naa_adv,naa_adv_pred)
            psnr_key=fia_end_point+"_"+"naa_total_psnr_white"
            ssim_key=fia_end_point+"_"+"naa_total_ssim_white"
            mse_key=fia_end_point+"_"+"naa_total_mse_white"
            rmse_key=fia_end_point+"_"+"naa_total_rmse_white"
            rmse_w_w_key=fia_end_point+"_"+"naa_total_rmse_w_w_white"
            naa_metrics_dict[psnr_key]+=naa_white_psnr
            naa_metrics_dict[ssim_key]+=naa_white_ssim
            naa_metrics_dict[mse_key]+=naa_white_mse
            naa_metrics_dict[rmse_key]+=naa_white_rmse
            naa_metrics_dict[rmse_w_w_key]+=naa_white_rmse_w_w

            for black_box_model in black_box_model_list:
                black_box_optimizer=black_box_model_op_dict[black_box_model]
                #black box setting
                #fia_adv_pred_black, fia_adv1_mask_black=black_box_optimizer.Clean_with_img(fia_adv)
                naa_adv_pred_black, naa_adv1_mask_black=black_box_optimizer.Clean_with_img(naa_adv)

                #fia_adv1_black_box_show = img_show(fia_adv, fia_adv_pred_black, fia_adv1_mask_black,  config='FMA')
                naa_adv1_black_box_show = img_show(naa_adv, naa_adv_pred_black, naa_adv1_mask_black,  config='FMA')
                all_images = [naa_adv1_black_box_show]
                all_images_show = all_image_concat(all_images)
                all_images_show.save(os.path.join(res_save_path,'%s-black-fia-naa-box-atk-%s-%s.jpg')%(t,black_box_model,fia_end_point))

                #fia_black_psnr, fia_black_ssim, fia_black_mse, fia_black_rmse, fia_black_rmse_w_w = env.get_index(fia_adv, fia_adv_pred_black)
                #psnr_key=fia_end_point+"_"+fia_metrics_list_black[0]+"_"+black_box_model
                #ssim_key=fia_end_point+"_"+fia_metrics_list_black[1]+"_"+black_box_model
                #mse_key=fia_end_point+"_"+fia_metrics_list_black[2]+"_"+black_box_model
                #rmse_key=fia_end_point+"_"+fia_metrics_list_black[3]+"_"+black_box_model
                #rmse_w_w_key=fia_end_point+"_"+fia_metrics_list_black[4]+"_"+black_box_model
                #fia_metrics_dict[psnr_key]+=fia_black_psnr
                #fia_metrics_dict[ssim_key]+=fia_black_ssim
                #fia_metrics_dict[mse_key]+=fia_black_mse
                #fia_metrics_dict[rmse_key]+=fia_black_rmse
                #fia_metrics_dict[rmse_w_w_key]+=fia_black_rmse_w_w

                naa_black_psnr, naa_black_ssim, naa_black_mse, naa_black_rmse, naa_black_rmse_w_w = env.get_index(naa_adv, naa_adv_pred_black)
                psnr_key=fia_end_point+"_"+naa_metrics_list_black[0]+"_"+black_box_model
                ssim_key=fia_end_point+"_"+naa_metrics_list_black[1]+"_"+black_box_model
                mse_key=fia_end_point+"_"+naa_metrics_list_black[2]+"_"+black_box_model
                rmse_key=fia_end_point+"_"+naa_metrics_list_black[3]+"_"+black_box_model
                rmse_w_w_key=fia_end_point+"_"+naa_metrics_list_black[4]+"_"+black_box_model
                naa_metrics_dict[psnr_key]+=naa_black_psnr
                naa_metrics_dict[ssim_key]+=naa_black_ssim
                naa_metrics_dict[mse_key]+=naa_black_mse
                naa_metrics_dict[rmse_key]+=naa_black_rmse
                naa_metrics_dict[rmse_w_w_key]+=naa_black_rmse_w_w

        for end_point in end_points:

            #fca
            fma_adv,fma_adv_pred,fma_adv_mask = optimizer.FMA(img_source,logo_path,seed,end_point,end_points)

            fma_adv1_white_box_show = img_show(fma_adv,fma_adv_pred,fma_adv_mask,  config='FMA')

            all_images = [fma_adv1_white_box_show]
            all_images_show = all_image_concat(all_images)
            res_save_path=args.res_save_path+'/'+args.white_box_model
            res_save_path=res_save_path+'/'+args.res_save_specific_path
            if not os.path.exists(res_save_path):
                os.makedirs(res_save_path)
            all_images_show.save(os.path.join(res_save_path,'%s-white-fma-box-atk-%s-%s.jpg')%(t,args.white_box_model,end_point))

            fma_white_psnr, fma_white_ssim, fma_white_mse, fma_white_rmse, fma_white_rmse_w_w =  env.get_index(fma_adv,fma_adv_pred)
            psnr_key=end_point+"_"+"fma_total_psnr_white"
            ssim_key=end_point+"_"+"fma_total_ssim_white"
            mse_key=end_point+"_"+"fma_total_mse_white"
            rmse_key=end_point+"_"+"fma_total_rmse_white"
            rmse_w_w_key=end_point+"_"+"fma_total_rmse_w_w_white"
            fma_metrics_dict[psnr_key]+=fma_white_psnr
            fma_metrics_dict[ssim_key]+=fma_white_ssim
            fma_metrics_dict[mse_key]+=fma_white_mse
            fma_metrics_dict[rmse_key]+=fma_white_rmse
            fma_metrics_dict[rmse_w_w_key]+=fma_white_rmse_w_w

            for black_box_model in black_box_model_list:
                black_box_optimizer=black_box_model_op_dict[black_box_model]
                #black box setting
                fma_adv_pred_black, fma_adv1_mask_black=black_box_optimizer.Clean_with_img(fma_adv)

                fma_adv1_black_box_show = img_show(fma_adv, fma_adv_pred_black, fma_adv1_mask_black,  config='FMA')
                all_images = [fma_adv1_black_box_show]
                all_images_show = all_image_concat(all_images)
                all_images_show.save(os.path.join(res_save_path,'%s-black-fma-box-atk-%s-%s.jpg')%(t,black_box_model,end_point))

                fma_black_psnr, fma_black_ssim, fma_black_mse, fma_black_rmse, fma_black_rmse_w_w = env.get_index(fma_adv, fma_adv_pred_black)
                psnr_key=end_point+"_"+fma_metrics_list_black[0]+"_"+black_box_model
                ssim_key=end_point+"_"+fma_metrics_list_black[1]+"_"+black_box_model
                mse_key=end_point+"_"+fma_metrics_list_black[2]+"_"+black_box_model
                rmse_key=end_point+"_"+fma_metrics_list_black[3]+"_"+black_box_model
                rmse_w_w_key=end_point+"_"+fma_metrics_list_black[4]+"_"+black_box_model
                fma_metrics_dict[psnr_key]+=fma_black_psnr
                fma_metrics_dict[ssim_key]+=fma_black_ssim
                fma_metrics_dict[mse_key]+=fma_black_mse
                fma_metrics_dict[rmse_key]+=fma_black_rmse
                fma_metrics_dict[rmse_w_w_key]+=fma_black_rmse_w_w

        if t%100==0:
            tqdm.write(str(t))
            tqdm.write("Clean  white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict["clean_total_psnr_white"]/t, overall_metrics_dict["clean_total_ssim_white"]/t, overall_metrics_dict["clean_total_mse_white"]/t, overall_metrics_dict["clean_total_rmse_white"]/t, overall_metrics_dict["clean_total_rmse_w_w_white"]/t))
            tqdm.write("Random white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict["rn_total_psnr_white"]/t, overall_metrics_dict["rn_total_ssim_white"]/t, overall_metrics_dict["rn_total_mse_white"]/t, overall_metrics_dict["rn_total_rmse_white"]/t, overall_metrics_dict["rn_total_rmse_w_w_white"]/t))
            tqdm.write("IWV    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict["iwv_total_psnr_white"]/t, overall_metrics_dict["iwv_total_ssim_white"]/t, overall_metrics_dict["iwv_total_mse_white"]/t, overall_metrics_dict["iwv_total_rmse_white"]/t, overall_metrics_dict["iwv_total_rmse_w_w_white"]/t))
            
           #FIA
           # tqdm.write("--------------------------FIA White--------------------------------")
           # for fia_end_point in fia_end_points:
           #     psnr_key=fia_end_point+"_"+"fia_total_psnr_white"
           #     ssim_key=fia_end_point+"_"+"fia_total_ssim_white"
           #     mse_key=fia_end_point+"_"+"fia_total_mse_white"
           #     rmse_key=fia_end_point+"_"+"fia_total_rmse_white"
           #     rmse_w_w_key=fia_end_point+"_"+"fia_total_rmse_w_w_white"
           #     tqdm.write(fia_end_point+"_"+"fia    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fia_metrics_dict[psnr_key]/t, fia_metrics_dict[ssim_key]/t, fia_metrics_dict[mse_key]/t, fia_metrics_dict[rmse_key]/t, fia_metrics_dict[rmse_w_w_key]/t))
            #NAA
            tqdm.write("--------------------------NAA White--------------------------------")
            for fia_end_point in fia_end_points:
                psnr_key=fia_end_point+"_"+"naa_total_psnr_white"
                ssim_key=fia_end_point+"_"+"naa_total_ssim_white"
                mse_key=fia_end_point+"_"+"naa_total_mse_white"
                rmse_key=fia_end_point+"_"+"naa_total_rmse_white"
                rmse_w_w_key=fia_end_point+"_"+"naa_total_rmse_w_w_white"
                tqdm.write(fia_end_point+"_"+"naa    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(naa_metrics_dict[psnr_key]/t, naa_metrics_dict[ssim_key]/t, naa_metrics_dict[mse_key]/t, naa_metrics_dict[rmse_key]/t, naa_metrics_dict[rmse_w_w_key]/t))
            #FMA
            tqdm.write("--------------------------FMA White--------------------------------")
            for end_point in end_points:
                psnr_key=end_point+"_"+"fma_total_psnr_white"
                ssim_key=end_point+"_"+"fma_total_ssim_white"
                mse_key=end_point+"_"+"fma_total_mse_white"
                rmse_key=end_point+"_"+"fma_total_rmse_white"
                rmse_w_w_key=end_point+"_"+"fma_total_rmse_w_w_white"
                tqdm.write(end_point+"_"+"fma    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fma_metrics_dict[psnr_key]/t, fma_metrics_dict[ssim_key]/t, fma_metrics_dict[mse_key]/t, fma_metrics_dict[rmse_key]/t, fma_metrics_dict[rmse_w_w_key]/t))

            for black_box_model in black_box_model_list:
                tqdm.write("-------------------------- black %s--------------------------------"%(black_box_model))
                clean_psnr_key="clean_total_psnr_black"+"_"+black_box_model
                clean_ssim_key="clean_total_ssim_black"+"_"+black_box_model
                clean_mse_key="clean_total_mse_black"+"_"+black_box_model
                clean_rmse_key="clean_total_rmse_black"+"_"+black_box_model
                clean_rmse_w_w_key="clean_total_rmse_w_w_black"+"_"+black_box_model

                rn_psnr_key="rn_total_psnr_black"+"_"+black_box_model
                rn_ssim_key="rn_total_ssim_black"+"_"+black_box_model
                rn_mse_key="rn_total_mse_black"+"_"+black_box_model
                rn_rmse_key="rn_total_rmse_black"+"_"+black_box_model
                rn_rmse_w_w_key="rn_total_rmse_w_w_black"+"_"+black_box_model

                iwv_psnr_key="iwv_total_psnr_black"+"_"+black_box_model
                iwv_ssim_key="iwv_total_ssim_black"+"_"+black_box_model
                iwv_mse_key="iwv_total_mse_black"+"_"+black_box_model
                iwv_rmse_key="iwv_total_rmse_black"+"_"+black_box_model
                iwv_rmse_w_w_key="iwv_total_rmse_w_w_black"+"_"+black_box_model

                tqdm.write("Clean  black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict[clean_psnr_key]/t, overall_metrics_dict[clean_ssim_key]/t, overall_metrics_dict[clean_mse_key]/t, overall_metrics_dict[clean_rmse_key]/t, overall_metrics_dict[clean_rmse_w_w_key]/t))
                tqdm.write("Random  black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict[rn_psnr_key]/t, overall_metrics_dict[rn_ssim_key]/t, overall_metrics_dict[rn_mse_key]/t, overall_metrics_dict[rn_rmse_key]/t, overall_metrics_dict[rn_rmse_w_w_key]/t))
                tqdm.write("IWV  black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict[iwv_psnr_key]/t, overall_metrics_dict[iwv_ssim_key]/t, overall_metrics_dict[iwv_mse_key]/t, overall_metrics_dict[iwv_rmse_key]/t, overall_metrics_dict[iwv_rmse_w_w_key]/t))
                tqdm.write("-------------------------")
                #for fia_end_point in fia_end_points:
                #    psnr_key=fia_end_point+"_"+"fia_total_psnr_black"+"_"+black_box_model
                #    ssim_key=fia_end_point+"_"+"fia_total_ssim_black"+"_"+black_box_model
                #    mse_key=fia_end_point+"_"+"fia_total_mse_black"+"_"+black_box_model
                #    rmse_key=fia_end_point+"_"+"fia_total_rmse_black"+"_"+black_box_model
                #    rmse_w_w_key=fia_end_point+"_"+"fia_total_rmse_w_w_black"+"_"+black_box_model
                #    tqdm.write(fia_end_point+"_"+"fia    black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fia_metrics_dict[psnr_key]/t, fia_metrics_dict[ssim_key]/t, fia_metrics_dict[mse_key]/t, fia_metrics_dict[rmse_key]/t, fia_metrics_dict[rmse_w_w_key]/t))
                tqdm.write("-------------------------")
                for fia_end_point in fia_end_points:
                    psnr_key=fia_end_point+"_"+"naa_total_psnr_black"+"_"+black_box_model
                    ssim_key=fia_end_point+"_"+"naa_total_ssim_black"+"_"+black_box_model
                    mse_key=fia_end_point+"_"+"naa_total_mse_black"+"_"+black_box_model
                    rmse_key=fia_end_point+"_"+"naa_total_rmse_black"+"_"+black_box_model
                    rmse_w_w_key=fia_end_point+"_"+"naa_total_rmse_w_w_black"+"_"+black_box_model
                    tqdm.write(fia_end_point+"_"+"naa    black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(naa_metrics_dict[psnr_key]/t, naa_metrics_dict[ssim_key]/t, naa_metrics_dict[mse_key]/t, naa_metrics_dict[rmse_key]/t, naa_metrics_dict[rmse_w_w_key]/t))
                tqdm.write("-------------------------")
                for end_point in end_points:
                    psnr_key=end_point+"_"+"fma_total_psnr_black"+"_"+black_box_model
                    ssim_key=end_point+"_"+"fma_total_ssim_black"+"_"+black_box_model
                    mse_key=end_point+"_"+"fma_total_mse_black"+"_"+black_box_model
                    rmse_key=end_point+"_"+"fma_total_rmse_black"+"_"+black_box_model
                    rmse_w_w_key=end_point+"_"+"fma_total_rmse_w_w_black"+"_"+black_box_model
                    tqdm.write(end_point+"_"+"fma    black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fma_metrics_dict[psnr_key]/t, fma_metrics_dict[ssim_key]/t, fma_metrics_dict[mse_key]/t, fma_metrics_dict[rmse_key]/t, fma_metrics_dict[rmse_w_w_key]/t))
        ##---fma

      
        #Featrue Map Attack
        #all_images = [clean_show,random_show,adv1_show,adv2_show]
        # all_images = [clean_show,random_show,adv2_show]
        # all_images_show = all_image_concat(all_images)
        # all_images_show.save(os.path.join(args.save_path,'effect_show-%s-%d.jpg'%(args.model,t)))
    tqdm.write("--------------------------FINAL--------------------------------")
    ###---baseline
    tqdm.write("Clean  white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict["clean_total_psnr_white"]/args.num_img, overall_metrics_dict["clean_total_ssim_white"]/args.num_img, overall_metrics_dict["clean_total_mse_white"]/args.num_img, overall_metrics_dict["clean_total_rmse_white"]/args.num_img, overall_metrics_dict["clean_total_rmse_w_w_white"]/args.num_img))
    tqdm.write("Random white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict["rn_total_psnr_white"]/args.num_img, overall_metrics_dict["rn_total_ssim_white"]/args.num_img, overall_metrics_dict["rn_total_mse_white"]/args.num_img, overall_metrics_dict["rn_total_rmse_white"]/args.num_img, overall_metrics_dict["rn_total_rmse_w_w_white"]/args.num_img))
    tqdm.write("IWV    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict["iwv_total_psnr_white"]/args.num_img, overall_metrics_dict["iwv_total_ssim_white"]/args.num_img, overall_metrics_dict["iwv_total_mse_white"]/args.num_img, overall_metrics_dict["iwv_total_rmse_white"]/args.num_img, overall_metrics_dict["iwv_total_rmse_w_w_white"]/args.num_img))
    
    #FIA
#    tqdm.write("--------------------------FIA White--------------------------------")
    #for fia_end_point in fia_end_points:
    #    psnr_key=fia_end_point+"_"+"fia_total_psnr_white"
    #    ssim_key=fia_end_point+"_"+"fia_total_ssim_white"
    #    mse_key=fia_end_point+"_"+"fia_total_mse_white"
    #    rmse_key=fia_end_point+"_"+"fia_total_rmse_white"
    #    rmse_w_w_key=fia_end_point+"_"+"fia_total_rmse_w_w_white"
    #    tqdm.write(fia_end_point+"_"+"fia    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fia_metrics_dict[psnr_key]/args.num_img, fia_metrics_dict[ssim_key]/args.num_img, fia_metrics_dict[mse_key]/args.num_img, fia_metrics_dict[rmse_key]/args.num_img, fia_metrics_dict[rmse_w_w_key]/args.num_img))
    #NAA
    tqdm.write("--------------------------NAA White--------------------------------")
    for fia_end_point in fia_end_points:
        psnr_key=fia_end_point+"_"+"naa_total_psnr_white"
        ssim_key=fia_end_point+"_"+"naa_total_ssim_white"
        mse_key=fia_end_point+"_"+"naa_total_mse_white"
        rmse_key=fia_end_point+"_"+"naa_total_rmse_white"
        rmse_w_w_key=fia_end_point+"_"+"naa_total_rmse_w_w_white"
        tqdm.write(fia_end_point+"_"+"naa    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(naa_metrics_dict[psnr_key]/args.num_img, naa_metrics_dict[ssim_key]/args.num_img, naa_metrics_dict[mse_key]/args.num_img, naa_metrics_dict[rmse_key]/args.num_img, naa_metrics_dict[rmse_w_w_key]/args.num_img))
    #FMA
    tqdm.write("--------------------------FMA White--------------------------------")
    for end_point in end_points:
        psnr_key=end_point+"_"+"fma_total_psnr_white"
        ssim_key=end_point+"_"+"fma_total_ssim_white"
        mse_key=end_point+"_"+"fma_total_mse_white"
        rmse_key=end_point+"_"+"fma_total_rmse_white"
        rmse_w_w_key=end_point+"_"+"fma_total_rmse_w_w_white"
        tqdm.write(end_point+"_"+"fma    white: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fma_metrics_dict[psnr_key]/args.num_img, fma_metrics_dict[ssim_key]/args.num_img, fma_metrics_dict[mse_key]/args.num_img, fma_metrics_dict[rmse_key]/args.num_img, fma_metrics_dict[rmse_w_w_key]/args.num_img))

    for black_box_model in black_box_model_list:
        tqdm.write("-------------------------- black %s--------------------------------"%(black_box_model))
        clean_psnr_key="clean_total_psnr_black"+"_"+black_box_model
        clean_ssim_key="clean_total_ssim_black"+"_"+black_box_model
        clean_mse_key="clean_total_mse_black"+"_"+black_box_model
        clean_rmse_key="clean_total_rmse_black"+"_"+black_box_model
        clean_rmse_w_w_key="clean_total_rmse_w_w_black"+"_"+black_box_model

        rn_psnr_key="rn_total_psnr_black"+"_"+black_box_model
        rn_ssim_key="rn_total_ssim_black"+"_"+black_box_model
        rn_mse_key="rn_total_mse_black"+"_"+black_box_model
        rn_rmse_key="rn_total_rmse_black"+"_"+black_box_model
        rn_rmse_w_w_key="rn_total_rmse_w_w_black"+"_"+black_box_model

        iwv_psnr_key="iwv_total_psnr_black"+"_"+black_box_model
        iwv_ssim_key="iwv_total_ssim_black"+"_"+black_box_model
        iwv_mse_key="iwv_total_mse_black"+"_"+black_box_model
        iwv_rmse_key="iwv_total_rmse_black"+"_"+black_box_model
        iwv_rmse_w_w_key="iwv_total_rmse_w_w_black"+"_"+black_box_model

        tqdm.write("Clean  black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict[clean_psnr_key]/args.num_img, overall_metrics_dict[clean_ssim_key]/args.num_img, overall_metrics_dict[clean_mse_key]/args.num_img, overall_metrics_dict[clean_rmse_key]/args.num_img, overall_metrics_dict[clean_rmse_w_w_key]/args.num_img))
        tqdm.write("Random  black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict[rn_psnr_key]/args.num_img, overall_metrics_dict[rn_ssim_key]/args.num_img, overall_metrics_dict[rn_mse_key]/args.num_img, overall_metrics_dict[rn_rmse_key]/args.num_img, overall_metrics_dict[rn_rmse_w_w_key]/args.num_img))
        tqdm.write("IWV  black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(overall_metrics_dict[iwv_psnr_key]/args.num_img, overall_metrics_dict[iwv_ssim_key]/args.num_img, overall_metrics_dict[iwv_mse_key]/args.num_img, overall_metrics_dict[iwv_rmse_key]/args.num_img, overall_metrics_dict[iwv_rmse_w_w_key]/args.num_img))
        #tqdm.write("-------------------------")
        #for fia_end_point in fia_end_points:
        #    psnr_key=fia_end_point+"_"+"fia_total_psnr_black"+"_"+black_box_model
        #    ssim_key=fia_end_point+"_"+"fia_total_ssim_black"+"_"+black_box_model
        #    mse_key=fia_end_point+"_"+"fia_total_mse_black"+"_"+black_box_model
        #    rmse_key=fia_end_point+"_"+"fia_total_rmse_black"+"_"+black_box_model
        #    rmse_w_w_key=fia_end_point+"_"+"fia_total_rmse_w_w_black"+"_"+black_box_model
        #    tqdm.write(fia_end_point+"_"+"fia    black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fia_metrics_dict[psnr_key]/args.num_img, fia_metrics_dict[ssim_key]/args.num_img, fia_metrics_dict[mse_key]/args.num_img, fia_metrics_dict[rmse_key]/args.num_img, fia_metrics_dict[rmse_w_w_key]/args.num_img))
        tqdm.write("-------------------------")
        for fia_end_point in fia_end_points:
            psnr_key=fia_end_point+"_"+"naa_total_psnr_black"+"_"+black_box_model
            ssim_key=fia_end_point+"_"+"naa_total_ssim_black"+"_"+black_box_model
            mse_key=fia_end_point+"_"+"naa_total_mse_black"+"_"+black_box_model
            rmse_key=fia_end_point+"_"+"naa_total_rmse_black"+"_"+black_box_model
            rmse_w_w_key=fia_end_point+"_"+"naa_total_rmse_w_w_black"+"_"+black_box_model
            tqdm.write(fia_end_point+"_"+"naa    black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(naa_metrics_dict[psnr_key]/args.num_img, naa_metrics_dict[ssim_key]/args.num_img, naa_metrics_dict[mse_key]/args.num_img, naa_metrics_dict[rmse_key]/args.num_img, naa_metrics_dict[rmse_w_w_key]/args.num_img))
        tqdm.write("-------------------------")
        for end_point in end_points:
            psnr_key=end_point+"_"+"fma_total_psnr_black"+"_"+black_box_model
            ssim_key=end_point+"_"+"fma_total_ssim_black"+"_"+black_box_model
            mse_key=end_point+"_"+"fma_total_mse_black"+"_"+black_box_model
            rmse_key=end_point+"_"+"fma_total_rmse_black"+"_"+black_box_model
            rmse_w_w_key=end_point+"_"+"fma_total_rmse_w_w_black"+"_"+black_box_model
            tqdm.write(end_point+"_"+"fma    black: PSNR: %.4f SSIM: %.4f MSE: %.4f RMSE: %.4f RMSE_w: %.4f"%(fma_metrics_dict[psnr_key]/args.num_img, fma_metrics_dict[ssim_key]/args.num_img, fma_metrics_dict[mse_key]/args.num_img, fma_metrics_dict[rmse_key]/args.num_img, fma_metrics_dict[rmse_w_w_key]/args.num_img))
    #nni.report_final_result(fma_metrics_dict[rmse_w_w_key]/args.num_img)
    ###---fma

if __name__ == '__main__':

    argparser = argparse.ArgumentParser()
    argparser.add_argument('--white_box_model', type=str, help='Watermark Removal Network (WDNet,SplitNet,BVMR,SLBR)', default='WDNet')
    argparser.add_argument('--black_box_model_list', type=str, help='Watermark Removal Network (WDNet,SplitNet,BVMR,SLBR)', default='SplitNet')
    argparser.add_argument('--load_path', type=str,default='./model_parameter/wv/WDNet_G.pkl')
    argparser.add_argument('--image_path', type=str,default='./dataset/CLWD/test/Watermark_free_image/')
    argparser.add_argument('--logo_path', type=str,default='./dataset/CLWD/watermark_logo/train_color')
    argparser.add_argument('--epsilon', type=int, help='the bound of perturbation', default=8)##ab
    argparser.add_argument('--start_epsilon', type=int, help='the bound of random noise', default=8)
    argparser.add_argument('--step_alpha', type=int, help='step size', default=2)
    argparser.add_argument('--seed', type=int, help='random seed', default=160)
    argparser.add_argument('--num_img', type=int, help='imgsz', default=10000)
    argparser.add_argument('--attack_iter', type=int, default=6)#ab
    argparser.add_argument('--save_path', type=str,default='./visualization/WDNet/')
    argparser.add_argument('--res_save_path', type=str,default='./res/fma')
    argparser.add_argument('--res_save_specific_path', type=str,default='wd_sp')
    #nohup python FMA_Single_black_12.py > logs_black/wd_sp.log 2>&1 &
    args = argparser.parse_args()
    main()