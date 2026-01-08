package leetcode.L124;

class Solution1 {
    class TreeNode {
        int val;
        TreeNode left;
        TreeNode right;

        TreeNode() {
        }

        TreeNode(int val) {
            this.val = val;
        }

        TreeNode(int val, TreeNode left, TreeNode right) {
            this.val = val;
            this.left = left;
            this.right = right;
        }
    }

    private int maxSum = Integer.MIN_VALUE;

    public int maxPathSum(TreeNode root) {
        pathSum(root);
        return maxSum;
    }

    //递归得到左右子节点的最大贡献值
    public int pathSum(TreeNode root) {
        if (root == null) {
            return 0;
        }
        //计算左右子树最大贡献数量
        int left = Math.max(pathSum(root.left), 0);
        int right = Math.max(pathSum(root.right), 0);

        int res = root.val + left + right;
        maxSum = Math.max(res, maxSum);
        //返回的路径对于父节点来说只有一个
        return root.val + Math.max(left, right);
    }
}