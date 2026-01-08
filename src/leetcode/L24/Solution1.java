package leetcode.L24;

import leetcode.L2.Solution;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/11 10:10
 */
public class Solution1 {
    public ListNode swapPairs(ListNode head) {
        if (head == null) {
            return head;
        }
        ListNode dummy = new ListNode(0);
        dummy.next = head;
        ListNode lastHead = dummy;
        ListNode tail = dummy.next;
        ListNode l1, l2;
        while (tail != null && tail.next != null) {
            tail = tail.next.next;
            l1 = lastHead.next;
            l2 = lastHead.next.next;
            ListNode[] listNodes = reverseTwo(l1, l2);
            lastHead.next = listNodes[0];
            listNodes[1].next = tail;
            lastHead=listNodes[1];
        }
        return dummy.next;
    }

    private ListNode[] reverseTwo(ListNode l1, ListNode l2) {
        l1.next=l2.next;
        l2.next=l1;
        return new ListNode[]{l2, l1};
    }

    public static void main(String[] args) {
        Solution1 solution1 = new Solution1();
        ListNode l = new ListNode(0, new ListNode(0, new ListNode(0, new ListNode(0,null))));
        ListNode pa = solution1.swapPairs(l);
    }
}
