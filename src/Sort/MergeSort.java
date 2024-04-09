package Sort;

public class MergeSort {
    private static void merge(int[] array, int low, int mid, int high) {
        int s1 = low;
        int e1 = mid;
        int s2 = mid + 1;
        int e2 = high;
        int[] tmpArr = new int[high - low + 1];
        int k = 0;
        //逐层分开
        while (s1 <= e1 && s2 <= e2) {
            //不加等号就不稳定
            if (array[s1] <= array[s2]) {
                tmpArr[k++] = array[s1++];
            } else {
                tmpArr[k++] = array[s2++];
            }
        }
        //一边为偶数一边为单数时，将多出的直接加到tmpArr中
        while (s1 <= e1) {
            tmpArr[k++] = array[s1++];
        }
        while (s2 <= e2) {
            tmpArr[k++] = array[s2++];
        }
        //写回到原来的数组
        for (int i = 0; i < k; i++) {
            array[i + low] = tmpArr[i];
        }
    }

    private static void mergeSortIn(int[] array, int low, int high) {
        //跳出条件
        if (low >= high) {
            return;
        }
        int mid = low + ((high - low) >> 1);
        mergeSortIn(array, low, mid);
        mergeSortIn(array, mid + 1, high);

        merge(array, low, mid, high);
    }

    public static void mergeSort(int[] array) {
        mergeSortIn(array, 0, array.length - 1);
    }
}
