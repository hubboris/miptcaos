.intel_syntax noprefix
.text
.global main
.extern readi64, writei32, nl, finish
.type main, @function
main:
    # TODO: считать число, сравнить половины и вывести результат.
    xor eax, eax
    ret
.size main, .-main
.section .note.GNU-stack,"",@progbits
