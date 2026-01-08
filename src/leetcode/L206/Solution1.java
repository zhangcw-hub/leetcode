package leetcode.L206;

import java.util.List;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/9 11:44
 */
public class Solution1 {
    public ListNode reverseList(ListNode head) {
        if (head==null) return null;
        ListNode dummy = new ListNode(0);
        dummy.next=head;
        ListNode tail=head;
        while (head.next != null) {
            tail=head.next;
            head.next=tail.next;
            tail.next=dummy.next;
            dummy.next=tail;
        }
        return dummy.next;
    }
}
