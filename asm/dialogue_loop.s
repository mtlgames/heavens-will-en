# Replaces the character loop of the dialogue draw function 0x88A5FBC (0x88A608C-0x88A6373).
# The function's own start and end stay: it has saved the registers and bound the font image, and after the loop it
# draws the page cursor at ($fp, 0x64($sp)).
#   $s7 text   $s5 character list   $fp x   0x64($sp) y   0x6C($sp) first x   0x60($sp) Japanese column count
#   0x6B($sp) brightness (byte)   $s1 alpha
# A byte under 0x80 is an English character: its cell is FIRST_CELL + byte, its advance is in WIDTHS (tools/engfont.py).
# Anything else is a Shift-JIS character, drawn as before: 16 px apart, a new line after 21.
# The colour styles of inline command type 0 are gone: the game's command table has none.
.set noreorder
    andi  $v0, $s1, 0xff
    sw    $v0, 0x58($sp)
    lbu   $v0, 0x6b($sp)
    sw    $v0, 0x5c($sp)
next:
    lbu   $s1, 0($s7)
    beqz  $s1, end
    addiu $v0, $zero, 0x0a
    beq   $s1, $v0, newline
    sltiu $v0, $s1, 0x80
    beqz  $v0, japanese
    lui   $v0, WIDTHS_HI
    addu  $v0, $v0, $s1
    lbu   $s0, WIDTHS_LO($v0)
    addiu $s2, $s1, FIRST_CELL
    b     draw
    addiu $s3, $zero, 1
newline:
    addiu $s7, $s7, 1
wrap:
    lw    $v0, 0x64($sp)
    addiu $v0, $v0, 18
    sw    $v0, 0x64($sp)
    sw    $zero, 0x60($sp)
    b     next
    lw    $fp, 0x6c($sp)
japanese:
    lw    $v0, 0x60($sp)
    addiu $v1, $zero, 21
    beq   $v0, $v1, wrap
    addiu $v0, $v0, 1
    sw    $v0, 0x60($sp)
    addiu $s3, $zero, 2
    addiu $s0, $zero, 16
    lbu   $v1, 1($s7)
    move  $s2, $zero
    move  $a0, $s5
find:
    lbu   $a1, 0($a0)
    lbu   $a2, 1($a0)
    bne   $a1, $s1, other
    nop
    beq   $a2, $v1, draw
    nop
other:
    addiu $s2, $s2, 1
    slti  $v0, $s2, 1024
    bnez  $v0, find
    addiu $a0, $a0, 2
    b     advance
    nop
draw:
    lw    $v0, 0x5c($sp)
    sw    $v0, 0($sp)
    sw    $v0, 4($sp)
    sw    $v0, 8($sp)
    lw    $v0, 0x58($sp)
    sw    $v0, 0xc($sp)
    addiu $v0, $zero, 0x7fff
    sw    $v0, 0x10($sp)
    move  $a0, $fp
    lw    $a1, 0x64($sp)
    addiu $a2, $zero, 16
    addiu $a3, $zero, 16
    andi  $t0, $s2, 31
    sll   $t0, $t0, 4
    srl   $t1, $s2, 5
    sll   $t1, $t1, 4
    addiu $t2, $zero, 16
    jal   DRAW_SPRITE
    addiu $t3, $zero, 16
advance:
    addu  $fp, $fp, $s0
    b     next
    addu  $s7, $s7, $s3
end:
