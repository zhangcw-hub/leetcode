package leetcode.L102;

import java.util.*;

class Solution1 {
    public List<List<Integer>> levelOrder(TreeNode root) {
        List<List<Integer>> ans = new ArrayList<>();
        if (root == null) {
            return ans;
        }
        Deque<TreeNode> que = new LinkedList<>();
        que.offer(root);
        while (!que.isEmpty()) {
            int size = que.size();
            List<Integer> curr = new ArrayList<>();
            while (size > 0) {
                TreeNode currNode = que.poll();
                curr.add(currNode.val);
                if (currNode.left != null) {
                    que.offer(currNode.left);
                }
                if (currNode.right != null) {
                    que.offer(currNode.right);
                }
                size--;
            }
            ans.add(curr);
        }
        return ans;
    }
}