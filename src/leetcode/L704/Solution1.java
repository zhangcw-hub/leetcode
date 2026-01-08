package leetcode.L704;

class Solution1 {
    public static void main(String[] args) {
        Solution1 s = new Solution1();
        int[] arr = new int[]{-1, 0, 3, 5, 9, 12};
        int i = 0;
        int j = arr.length - 1;

//        int k = s.search1(arr, 0, j, 9);
//        System.out.println(k);
    }

    public int search(int[] nums, int target) {
        int low = 0, high = nums.length - 1;
        while (low <= high) {
            int mid = low + (high - low) / 2;
            if (nums[mid] == target) {
                return mid;
            }else if (nums[mid] < target) {
                low = mid + 1;
            }else  {
                high = mid - 1;
            }
        }
        return -1;
    }

}