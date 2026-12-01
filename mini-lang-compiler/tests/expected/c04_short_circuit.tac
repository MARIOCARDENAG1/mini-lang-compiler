d := 0
n := 0
ok := false
count := 0
d := 0
n := 10
t2 := d != 0
t1 := t2
ifFalse t1 goto L1
t3 := n / d
t4 := t3 > 1
t1 := t4
L1:
ok := t1
print ok
t6 := d == 0
t5 := t6
if t5 goto L2
t7 := n / d
t8 := t7 > 1
t5 := t8
L2:
ok := t5
print ok
count := 0
L3:
t10 := d != 0
t9 := t10
ifFalse t9 goto L5
t11 := n / d
t12 := t11 > 0
t9 := t12
L5:
ifFalse t9 goto L4
t13 := count + 1
count := t13
goto L3
L4:
print count
d := 4
L6:
t15 := d != 0
t14 := t15
ifFalse t14 goto L8
t16 := 20 / d
t17 := t16 >= 1
t14 := t17
L8:
ifFalse t14 goto L7
t18 := count + 1
count := t18
t19 := d - 1
d := t19
goto L6
L7:
print count
