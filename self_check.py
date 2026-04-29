define dso_local i32 @main() {
entry:
  %x = alloca i32, align 4
  store i32 1, ptr %x, align 4
  %a = sdiv i32 42, 0
  %b = load i32, ptr null, align 4
  ret i32 %a
}
