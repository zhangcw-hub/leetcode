package leetcode.L209;

class Solution {
  public int minSubArrayLen(int target, int[] nums) {
    int sum = 0, ans = Integer.MAX_VALUE;
    for (int i = 0, j = 0; i < nums.length; ) {
      while (sum < target && j < nums.length) {
        sum += nums[j++];
      }
      if (sum >= target) {
        ans = Math.min(ans, j - i);
      }
      sum -= nums[i++];
    }
    if (ans == Integer.MAX_VALUE) return 0;
    return ans;
  }

  public static void main(String[] args) {
    Solution s = new Solution();
    System.out.println(s.minSubArrayLen(7, new int[] {2, 3, 1, 2, 4, 3}));
  }
}
