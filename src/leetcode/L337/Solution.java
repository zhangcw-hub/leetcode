package leetcode.L337;

import java.util.HashMap;
import java.util.Map;

class Solution {
    public int rob(TreeNode root) {
        Map<TreeNode, Integer> map = new HashMap<>();
        return robAction(root, map);
    }

    private int robAction(TreeNode root, Map<TreeNode,Integer> map) {
        if (root == null) {
            return 0;
        }
        if (map.containsKey(root)) {
            return map.get(root);
        }
        Integer money = root.val;
        if (root.left != null) {
            money+=robAction(root.left.left,map)+robAction(root.left.right,map);
        }
        if (root.right != null) {
            money+=robAction(root.right.left,map)+robAction(root.right.right,map);
        }
        int res = Math.max(money, robAction(root.left, map) + robAction(root.right, map));
        map.put(root, res);
        return res;
    }
}


