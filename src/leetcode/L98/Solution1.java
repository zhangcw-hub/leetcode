//package leetcode.L98;
//
class Solution1 {
//    public boolean isValidBST(TreeNode root) {
//        return valid(root,Long.MIN_VALUE,Long.MAX_VALUE);
//    }
//    public boolean valid(TreeNode node,long lower,long upper) {
//
//    }
public static void main(String[] args) {
    //斐波那契数列
    int n = 10;
    int[] dp = new int[n + 1];
    dp[0] = 0;
    dp[1] = 1;
    for (int i = 2; i <= n; i++) {
        dp[i] = dp[i - 1] + dp[i - 2];
    }
    System.out.println(dp[n]);
    //最长公共子序列

}
}



