package leetcode.L141;

import java.util.List;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/9 14:53
 */
public class Solution1 {
    public boolean hasCycle(ListNode head) {
        if (head == null) return false;
        ListNode fast = head.next;
        ListNode slow = head;
        while (slow != fast) {
            if (fast == null || fast.next == null) {
                return false;
            }
            slow = slow.next;
            fast = fast.next.next;
        }
        return true;
    }
}
