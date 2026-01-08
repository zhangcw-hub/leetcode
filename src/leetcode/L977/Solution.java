package leetcode.L977;

import java.util.Arrays;

class Solution {
  public int[] sortedSquares(int[] nums) {
    int n = nums.length;
    int[] ans = new int[n];
    for (int i = 0, j = n - 1, k = n - 1; i <= j; ) {
      if (nums[i] * nums[i] > nums[j] * nums[j]) {
        ans[k--] = nums[i] * nums[i];
        ++i;
      } else {
        ans[k--] = nums[j] * nums[j];
        --j;
      }
    }
    return ans;
  }

  public static void main(String[] args) {
    Solution s = new Solution();
    System.out.println(Arrays.toString(s.sortedSquares1(new int[] {-5, -3, -2, -1})));
  }

  public int[] sortedSquares1(int[] nums) {
    if (nums == null || nums.length == 0) {
      return nums;
    }

    if (nums.length == 1) {
      return new int[] {nums[0] * nums[0]};
    }

    int n = nums.length;
    int split = 0;
    for (int i = 0; i < n; ++i) {
      if (nums[i] < 0) {
        nums[i] = -nums[i];
      } else {
        split = i;
        break;
      }
    }

    int[] ans = new int[n];
    int pos = 0;
    int left = split, right = split + 1;
    while (left >= 0 && right < n) {
      if (nums[left] * nums[left] > nums[right] * nums[right]) {
        ans[pos] = nums[right] * nums[right];
        right++;
      } else {
        ans[pos] = nums[left] * nums[left];
        left--;
      }
      pos++;
    }
    if (left == -1) {
      while (right < n) {
        ans[pos] = nums[right] * nums[right];
        right++;
        pos++;
      }
    }

    if (right == n) {
      while (left > 0) {
        ans[pos] = nums[left] * nums[left];
        left--;
        pos++;
      }
    }

    return ans;
  }
}
