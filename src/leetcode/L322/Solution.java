package leetcode.L322;

class Solution {
    public int coinChange(int[] coins, int amount) {
        //dp[i]表示凑成i需要的最少硬币数
        int[] dp = new int[amount + 1];
        dp[0] = 0;
        for (int j = 1; j <= amount; j++) {
            dp[j] = Integer.MAX_VALUE;
        }
        for (int j = 1; j <= amount; j++) {
            for (int i = 0; i < coins.length && j>=coins[i]; i++) {
                if (dp[j - coins[i]]!=Integer.MAX_VALUE){
                    dp[j] = Math.min(dp[j - coins[i]] + 1, dp[j]);
                }
            }
        }

        return dp[amount] == Integer.MAX_VALUE ? -1 : dp[amount];
    }
}