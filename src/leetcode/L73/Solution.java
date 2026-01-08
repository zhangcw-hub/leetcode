package leetcode.L73;

class Solution {
    public void setZeroes(int[][] matrix) {
        //使用标记矩阵辅助
        int m = matrix.length;
        int n = matrix[0].length;
        int[][] flag = new int[m][n];
        for (int i = 0; i < m; i++) {
            for (int j = 0; j < n; j++) {
                if (matrix[i][j] == 0) {
                    flag[i][j] = 1;
                }else {
                    flag[i][j] = 0;
                }
            }
        }
        //标记后遍历matrix为置0
        for (int i = 0; i < m; i++) {
            for (int j = 0; j < n; j++) {
                if (flag[i][j]==1) {
                    //这一行为0
                    for (int k = 0; k < n; k++) {
                        matrix[i][k] = 0;
                    }
                    //这一列为0
                    for (int k = 0; k < m; k++) {
                        matrix[k][j] = 0;
                    }
                }
            }
        }
    }
}