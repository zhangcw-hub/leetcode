package programmercarl.动态规划.C3;

class Solution {
    public int climbStairs(int n) {
        //使用dp数组效率更高
        int[] dp = new int[n + 1];
        dp[0] = 1;
        dp[1] = 1;
        for (int i = 2; i <= n; i++) {
            dp[i] = dp[i - 1] + dp[i - 2];
        }
        return dp[n];
    }
}