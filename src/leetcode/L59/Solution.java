package leetcode.L59;

class Solution {
  public int[][] generateMatrix(int n) {
    int[][] res = new int[n][n];
    int left = 0, right = n - 1, top = 0, bottom = n - 1;
    int num = 1;
    while (left <= right && top <= bottom) {
      for (int i = left; i < right; i++) {
        res[top][i] = num++;
      }
      for (int i = top; i < bottom; i++) {
        res[i][right] = num++;
      }
      for (int i = right; i > left; i--) {
        res[bottom][i] = num++;
      }
      for (int i = bottom; i > top; i--) {
        res[i][left] = num++;
      }
      left++;
      right--;
      top++;
      bottom--;
    }

    if (n % 2 != 0) {
      res[n / 2][n / 2] = num++;
    }
    return res;
  }

  public static void main(String[] args) {
    Solution s = new Solution();
    int[][] ints = s.generateMatrix(3);
  }
}
