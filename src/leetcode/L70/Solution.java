package leetcode.L70;

class Solution  {
    public int minCostClimbingStairs(int[] cost) {
        int n = cost.length;
        int[] dp = new int[n + 1];
        dp[0] = 0;
        //dp含义表示爬到当前楼梯要花费的最少费用
        dp[1] = cost[0];
        dp[2] = cost[1];
        for (int i = 3; i <= n; i++) {
            dp[i] = Math.min(dp[i - 1]+cost[i-1], dp[i - 2]+cost[i-2]);
        }
        return dp[n];
    }
}
