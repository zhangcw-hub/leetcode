package programmercarl.动态规划.C43;

class Solution {
    //i对应nums i-1
    public int findLength(int[] nums1, int[] nums2) {
        int res=0;
        int[][] dp = new int[nums1.length+1][nums2.length+1];
        for(int i=1;i<=nums1.length;i++){
            for(int j=1;j<=nums2.length;j++){
                if(nums1[i-1]==nums2[j-1]){
                    dp[i][j] = dp[i-1][j-1]+1;
                    //因为子数组是连续的，所以，当前元素相等只能由dp[i-1][j-1]推出来
                }
                if(dp[i][j]>res){
                    res=dp[i][j];
                }
            }
        }
        return res;
    }

    //i为对应i
    public int findLength1(int[] nums1, int[] nums2) {
        int res=0;
        int[][] dp = new int[nums1.length][nums2.length];
        for (int i = 0; i < nums1.length; i++) {
            if(nums1[i]==nums2[0]) dp[i][0]=1;
        }
        for (int j = 0; j < nums2.length; j++) {
            if(nums1[0]==nums2[j]) dp[0][j]=1;
        }
        for (int i = 0; i < nums1.length; i++) {
            for (int j = 0; j < nums2.length; j++) {
                if(nums1[i]==nums2[j]&&j>0&&i>0){
                    dp[i][j]=dp[i-1][j-1]+1;
                }
                res=Math.max(dp[i][j],res);
            }
        }
        return res;
    }

}