package leetcode.L25;
/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/13 16:53
 */
public class Solution1 {
    public ListNode reverseKGroup(ListNode head, int k) {
        ListNode dummy = new ListNode(0);
        dummy.next=head;
        ListNode prev=dummy;
        ListNode tail=dummy;
        ListNode head1,tail1;
        while (head != null) {
            for (int i = 0; i < k; i++) {
                tail=tail.next;
                if (tail == null) {
                    return dummy.next;
                }
            }
            ListNode[] reverse = reverse(head, tail);
            head1 = reverse[0];
            tail1 = reverse[1];
            prev.next=head1;
            prev=tail1;
            tail=prev;
            head=tail1.next;
        }
        return dummy.next;
    }

    private ListNode[] reverse(ListNode curHead, ListNode curTail) {
        ListNode curDummy = new ListNode(0);
        curDummy.next=curHead;
        ListNode cur=curHead.next;
        ListNode nex= curTail.next;
        while (cur != null && cur != nex) {
            curHead.next=cur.next;
            cur.next=curDummy.next;
            curDummy.next=cur;
            cur=curHead.next;
        }
        return new ListNode[]{curDummy.next, curHead};
    }

    public static void main(String[] args) {
        ListNode s5 = new ListNode(5, null);
        ListNode s4 = new ListNode(4, s5);
        ListNode s3 = new ListNode(3, s4);
        ListNode s2 = new ListNode(2, s3);
        ListNode s1 = new ListNode(1, s2);
        Solution1 solution = new Solution1();
        solution.reverseKGroup(s1, 3);
    }
}
