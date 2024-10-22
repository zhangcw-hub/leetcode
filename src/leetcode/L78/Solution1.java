package leetcode.L78;

import java.util.ArrayList;
import java.util.List;

class Solution1 {
    List<List<Integer>> res;
    List<Integer> list = new ArrayList<>();

    public List<List<Integer>> subsets(int[] nums) {
        res = new ArrayList<>();
        backTracing(nums, 0);
        return res;
    }

    private void backTracing(int[] nums, int start) {
        res.add(new ArrayList<>(list));
        for (int i = 0; i < nums.length; i++) {
            list.add(nums[i]);
            backTracing(nums, i + 1);
            list.remove(list.size() - 1);
        }
    }
}
