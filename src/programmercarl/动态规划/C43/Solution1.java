package programmercarl.动态规划.C43;

class Solution1 {
    //思路最重要，
    public int findLength(int[] nums1, int[] nums2) {
        //dp[i][j]为在nums1和nums2中i-1和j-1
        int m = nums1.length;
        int n = nums2.length;
        int[][] dp = new int[m + 1][n + 1];
        int res = 0;
        for (int i = 1; i <= m; i++) {
            for (int j = 1; j <= n; j++) {
                if (nums1[i - 1] == nums2[j - 1]) {
                    dp[i][j] = dp[i - 1][j - 1] + 1;
                    res = Math.max(res, dp[i][j]);
                }
            }
        }
        return res;
    }
}