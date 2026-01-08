package leetcode.L48;

class Solution {
    public void rotate(int[][] matrix) {
        int n = matrix.length;
        int[][] asMatrix = new int[n][n];
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                asMatrix[j][n-1-i]=matrix[i][j];
            }
        }
        //遍历af
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                matrix[i][j] = asMatrix[i][j];
            }
        }
        return;
    }
}