package leetcode.L322;

import java.util.Arrays;

class Solution1 {
    public int coinChange(int[] coins, int amount) {
        //dp[i]表示凑成i需要的最少硬币数
        int[] dp = new int[amount + 1];
        for (int j = 1; j <= amount; j++) {
            dp[j] = amount + 1;
        }
        dp[0] = 0;
        for (int j = 1; j <= amount; j++) {
            for (int coin : coins) {
                if (j >= coin) {
                    dp[j] = Math.min(dp[j - coin] + 1, dp[j]);
                }
            }
        }

        return dp[amount] == amount + 1 ? -1 : dp[amount];
    }
}