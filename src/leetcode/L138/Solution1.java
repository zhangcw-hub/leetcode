package leetcode.L138;

import java.util.HashMap;
import java.util.Map;

/**
 * <p>
 * <p/>
 *
 * @author zhangchengwei1
 * @since 2025/1/13 17:58
 */
public class Solution1 {
    Map<Node, Node> map = new HashMap<>();
    public Node copyRandomList(Node head) {
        if (head==null) return head;
        if (!map.containsKey(head)) {
            Node headNew = new Node(head.val);
            map.put(head, headNew);
            headNew.next = copyRandomList(head.next);
            headNew.random = copyRandomList(head.random);
        }
        return map.get(head);
    }
}
