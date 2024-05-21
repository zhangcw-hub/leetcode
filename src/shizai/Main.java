package shizai;

import java.awt.*;
import java.util.concurrent.Callable;

public class Main {
    //volatile int bananas=100;
/*    class  monkey implements Callable<Integer> {
        @Override
        public Integer call() throws Exception {

            return 0;
        }
    }*/

    public static void main(String[] args) {
        int peachs=100;
        int monkey1=0,monkey2=0,monkey3=0;
        while (peachs > 0) {
            int monkey1EatNum=eat();
            peachs-=eat();
            peachs-=eat();
            peachs-=eat();
        }
        System.out.println(monkey1);
        System.out.println(monkey2);
        System.out.println(monkey3);
    }

    public static int eat() {
        double random= Math.random();
        if (random*3 <=1 ) {
            return 1;
        }else if (random*3 <=2){
            return 2;
        }else{
            return 3;
        }
    }
}
