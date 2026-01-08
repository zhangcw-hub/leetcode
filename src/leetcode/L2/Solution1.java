package leetcode.L2;

import java.util.List;

public class Solution1 {
    public ListNode addTwoNumbers(ListNode l1, ListNode l2) {
        int carry=0;
        ListNode dummy = new ListNode(0);
        ListNode head = dummy;
        while (l1 != null || l2 != null) {
            int val1 = l1 != null ? l1.val : 0;
            int val2 = l2 != null ? l2.val : 0;
            int currentVal = (val1 + val2+ carry) % 10 ;
            carry = (val1 + val2+carry) / 10;
            ListNode currentNode = new ListNode(currentVal);
            head.next=currentNode;
            head = head.next;
            if (l1 != null) {
                l1 = l1.next;
            }
            if (l2 != null) {
                l2 = l2.next;
            }
        }
        if (carry>0){
            head.next=new ListNode(carry);
            head = head.next;
        }
        return dummy.next;
    }
}