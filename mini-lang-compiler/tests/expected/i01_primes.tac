candidate := 0
divisor := 0
is_prime := false
count := 0
candidate := 2
count := 0
L1:
ifFalse candidate <= 30 goto L2
is_prime := true
divisor := 2
L3:
t2 := divisor * divisor
t3 := t2 <= candidate
t1 := t3
ifFalse t1 goto L5
t1 := is_prime
L5:
ifFalse t1 goto L4
t4 := candidate % divisor
ifFalse t4 == 0 goto L6
is_prime := false
L6:
t5 := divisor + 1
divisor := t5
goto L3
L4:
ifFalse is_prime goto L7
print candidate
t6 := count + 1
count := t6
L7:
t7 := candidate + 1
candidate := t7
goto L1
L2:
print count
