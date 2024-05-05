package programmercarl.动态规划.C17;

class Solution {
    public int findMaxForm(String[] strs, int m, int n) {
        //
        int zeroNums,oneNums;
        int[][] dp = new int[m+1][n+1];//dp中的值是添加了子集的数量
        for (String str : strs) {//遍历背包物品
            //遍历背包容量
            zeroNums = 0;
            oneNums = 0;
            for (char c : str.toCharArray()) {
                if (c == '0') {
                    zeroNums++;
                }else {
                    oneNums++;
                }
            }
            for(int i=m;i>=zeroNums;i--){
                for(int j=n;j>=oneNums;j--){
                    dp[i][j]=Math.max(dp[i][j],dp[i-zeroNums][j-oneNums]+1);//这里+1是添加集合的数量
                }
            }
        }
        return dp[m][n];
    }
}