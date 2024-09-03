package programmercarl.动态规划.C46;

class Solution {
    public int maxSubArray(int[] nums) {
        //dp含义
        int[] dp = new int[nums.length];
        //dp初始化
        dp[0]=nums[0];
        //dp取值为
        for (int i = 0; i <nums.length ; i++) {
            dp[i]=Math.max(dp[i]+nums[i],nums[i]);
        }
        return dp[nums.length-1];
    }
}