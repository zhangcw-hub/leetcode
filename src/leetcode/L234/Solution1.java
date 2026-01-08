package leetcode.L234;

import java.util.List;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/9 14:27
 */
public class Solution1 {

    ListNode frontNode;

    public boolean isPalindrome(ListNode head) {
        frontNode=head;
        return helper(head);
    }

    private boolean helper(ListNode currentNode) {
        if (currentNode != null) {
            //往下迭代到最后一层
            if (!helper(currentNode.next)) {
                return false;
            }
            if (currentNode.val != frontNode.val) {
                return false;
            }
            frontNode=frontNode.next;
        }
        return true;
    }
}
