package leetcode.L437;

/**
 * Definition for a binary tree node.
 * public class leetcode.L994.leetcode.TreeNode {
 *     int val;
 *     leetcode.L994.leetcode.TreeNode left;
 *     leetcode.L994.leetcode.TreeNode right;
 *     leetcode.L994.leetcode.TreeNode() {}
 *     leetcode.L994.leetcode.TreeNode(int val) { this.val = val; }
 *     leetcode.L994.leetcode.TreeNode(int val, leetcode.L994.leetcode.TreeNode left, leetcode.L994.leetcode.TreeNode right) {
 *         this.val = val;
 *         this.left = left;
 *         this.right = right;
 *     }
 * }
 */
class Solution1 {
    public int pathSum(TreeNode root, int targetSum) {
        if (root == null) {
            return 0;
        }
        int ret = rootSum(root, targetSum);
        ret += pathSum(root.left, targetSum);
        ret += pathSum(root.right, targetSum);
        return ret;
    }

    private int rootSum(TreeNode node,int targetSum) {
        if (node == null) {
            return 0;
        }
        int ret=0;
        int val = node.val;
        if (val == targetSum) {
            ret++;
        }
        ret += rootSum(node.left, targetSum - val);
        ret += rootSum(node.right, targetSum - val);
        return ret;
    }
}