# Replaces the character loop of the prompt draw function 0x88A5C7C (0x88A5D1C-0x88A5F8B). Only the four "take this
# EO?" prompts use it. The function's own start and end stay.
#   $s5 text   $s2 x   $s6 y   $fp first x   0x74($sp) line height   0x5C-0x68($sp) red, green, blue, alpha
# English only: a byte is its own cell number in the small font (tools/engfont.py), its advance is in WIDTHS.
.set noreorder
next:
    lbu   $s1, 0($s5)
    beqz  $s1, end
    addiu $v0, $zero, 0x0a
    beq   $s1, $v0, newline
    addiu $s5, $s5, 1
    sltiu $v0, $s1, 0x80
    beqz  $v0, next
    lw    $v0, 0x5c($sp)
    sw    $v0, 0($sp)
    lw    $v0, 0x60($sp)
    sw    $v0, 4($sp)
    lw    $v0, 0x64($sp)
    sw    $v0, 8($sp)
    lw    $v0, 0x68($sp)
    sw    $v0, 0xc($sp)
    addiu $v0, $zero, 0x7fff
    sw    $v0, 0x10($sp)
    move  $a0, $s2
    move  $a1, $s6
    addiu $a2, $zero, 16
    addiu $a3, $zero, 16
    andi  $t0, $s1, 31
    sll   $t0, $t0, 4
    srl   $t1, $s1, 5
    sll   $t1, $t1, 4
    addiu $t2, $zero, 16
    jal   DRAW_SPRITE
    addiu $t3, $zero, 16
    lui   $v0, WIDTHS_HI
    addu  $v0, $v0, $s1
    lbu   $v0, WIDTHS_LO($v0)
    b     next
    addu  $s2, $s2, $v0
newline:
    lw    $v0, 0x74($sp)
    addu  $s6, $s6, $v0
    b     next
    move  $s2, $fp
end:
