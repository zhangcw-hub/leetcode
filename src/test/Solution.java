package test;

import java.util.ArrayList;
import java.util.Arrays;

public class Solution {

    public void replace(int k, String s) {



    }

    public static void main(String[] args) {
        ArrayList<Integer> integers = new ArrayList<>();
        integers.add(1);
        integers.add(2);
        integers.add(3);
        ArrayList<Integer> integers1 = new ArrayList<>();
        for (Integer i : integers) {
            integers1.add(i);
        }
        integers.set(0,3);
        System.out.println(integers);
        System.out.println(integers1);
    }
}


