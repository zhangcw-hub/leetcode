package leetcode.L19;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/11 9:28
 */
public class Solution1 {
    public ListNode removeNthFromEnd(ListNode head, int n) {
        if (head == null) return null;
        ListNode fast = head;
        ListNode dummy = new ListNode(0);
        dummy.next=head;
        ListNode slowPrev = dummy;

        while (fast != null && n > 0) {
            fast = fast.next;
            n--;
        }
        while (fast != null) {
            fast = fast.next;
            slowPrev = slowPrev.next;
        }
        slowPrev.next = slowPrev.next.next;
        return dummy.next;
    }
}
