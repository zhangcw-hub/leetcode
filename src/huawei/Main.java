package huawei;

import java.util.Scanner;

public class Main {

    private static int res=0;

    public static void main(String[] args) {

        Scanner sc = new Scanner(System.in);
        String[] s = sc.nextLine().split(" ");
        int N = Integer.parseInt(s[0]);
        int S = Integer.parseInt(s[1]);
        //回溯
        //所有题目答完如果恰好为S分，则结果数+1
        Main m = new Main();
        m.answer(N,N,S,10);
        System.out.printf(String.valueOf(res));
    }

    public void answer(int N,int nTh, int S,int currNum) {
        if (nTh==0){
            return;
        }
        //终止条件,S==0
        if (nTh == 0&&currNum == S) {
            res++;
            return;
        }
        //正确:
        currNum=2*currNum;
        answer(N,nTh-1,S,currNum);
        currNum=currNum/2;

        //第n题
        int nNum=N-nTh+1;
        //错误
        currNum=currNum-nNum;
        answer(N,nTh-1,S,currNum);
        currNum=currNum+nNum;
    }
}
