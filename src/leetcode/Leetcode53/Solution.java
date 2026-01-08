package leetcode.Leetcode53;

class Solution {
    public int maxSubArray(int[] nums) {
        int maxSum = nums[0];
        int ans = maxSum;
        for (int i = 1; i < nums.length; i++) {
            ans = Math.max(ans + nums[i], nums[i]);
            maxSum = Math.max(maxSum, ans);
        }
        return maxSum;
    }
}