row := 0
col := 0
diag_sum := 0
off_count := 0
row := 1
diag_sum := 0
off_count := 0
L1:
ifFalse row <= 3 goto L2
col := 1
L3:
ifFalse col <= 3 goto L4
if row == col goto L5
t1 := off_count + 1
off_count := t1
goto L6
L5:
val := 0
t2 := row * 10
val := t2
t3 := diag_sum + val
diag_sum := t3
L6:
t4 := col + 1
col := t4
goto L3
L4:
t5 := row + 1
row := t5
goto L1
L2:
print diag_sum
print off_count
