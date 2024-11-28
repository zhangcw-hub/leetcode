package leetcode.L31;

class Solution {
    public void nextPermutation(int[] nums) {
        //1. 找到一个a[i]<a[i+1]
        //2. 找到一个a[j]>a[i]并交换
        //3. a[i+1]后面的交换
        int i = nums.length - 2;
        while (nums[i] >= nums[i + 1]) {
            i--;
        }


    }
}