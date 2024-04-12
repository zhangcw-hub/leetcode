package xiaohongshu.ACM0409;

import java.util.Scanner;

public class Acm2 {
    public static void main(String[] args) {
        //算法思想：使用优先队列对评论数排序，然后取出大于当前评论数的点赞数最多的求和计算最终值
        Scanner sc = new Scanner(System.in);
        String[] input = new String[3];
        for (int i = 0; i < 3; i++) {
            input[i] = sc.nextLine();
        }
        int n = Integer.parseInt(input[0].split(" ")[0]);
        int m = Integer.parseInt(input[0].split(" ")[1]);
        //
    }
}
