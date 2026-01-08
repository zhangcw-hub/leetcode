package leetcode.L704;

class Solution {
    public static void main(String[] args) {
        Solution s = new Solution();
        int[] arr = new int[]{-1, 0, 3, 5, 9, 12};
        int i = 0;
        int j = arr.length - 1;

        int k = s.search1(arr, 0, j, 9);
        System.out.println(k);
    }

    public int search(int[] nums, int target) {
        return search1(nums, 0, nums.length - 1, target);
    }

    private int search1(int[] arr, int low, int high, int target) {
        if (low > high) {
            return -1;
        }
        int mid = low + (high - low) / 2;
        if (arr[mid] == target) {
            return mid;
        } else if (arr[mid] < target) {
            return search1(arr, mid + 1, high, target);
        } else {
            return search1(arr, low, mid - 1, target);
        }
    }
}