package programmercarl.动态规划.C11;

public class BagProblem1 {
    public static void main(String[] args) {
        int[] weight = {1,3,4};
        int[] value = {15,20,30};
        int bagSize = 4;
        testWeightBagProblem(weight,value,bagSize);
    }

    /**
     * 动态规划获得结果
     * @param weight  物品的重量
     * @param value   物品的价值
     * @param bagSize 背包的容量
     */
    public static void testWeightBagProblem(int[] weight, int[] value, int bagSize){

        // 创建dp数组 容量为j的背包能包含0到i-1物品的最大价值量
        int goods = weight.length;  // 获取物品的数量
        int[][] dp = new int[goods][bagSize + 1];

        for (int i = 0; i < goods; i++) {}

        for (int j = 0; j <= bagSize; j++) {
            if (j>=weight[0]){
                dp[0][j] = value[0];
            }
        }

        for (int i = 0; i < goods; i++) {
            for (int j = 1; j < bagSize+1; j++) {
                if (j>=weight[i]){
                    dp[i][j] = Math.max(dp[i-1][j], dp[i-1][j-weight[i]] + value[i]);
                }else {
                    dp[i][j] = dp[i-1][j];
                }
            }
        }
        //dp[weight.length-1][bagSize]
    }
}
