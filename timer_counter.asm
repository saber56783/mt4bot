;===============================================================================
; UP-COUNTER TIMER - 正计时器
; 从0开始的递增计时器，支持用户设定分钟限制（1-99分钟）
;
; 硬件配置：
;   - CPU: Intel 8086/8088
;   - 8255 PPI: 键盘扫描和数码管显示驱动
;   - 8254 Programmable Interval Timer: 产生1秒中断
;   - 8259 Programmable Interrupt Controller: 中断管理（IRQ6）
;
; 功能：
;   1. 初始状态：显示器关闭，等待用户输入分钟限制
;   2. 数字键(0-9)：输入分钟限制（1-99），显示在数码管1和2
;   3. A键：启动计时（从00:00开始递增）
;   4. B键：暂停/继续计时
;   5. C键：停止并退出，关闭显示
;   6. 数码管分配：[分高位][分低位][秒高位][秒低位]
;   7. 达到上限：闪烁3次，自动返回初始状态
;===============================================================================

; 定义显示宏
%define DISPLAY_SIZE 4
%define TIME_SIZE 4
%define STATUS_SIZE 1

DATASEG SEGMENT PUBLIC
    ; ===== 显示相关 =====
    ; 数码管显示缓冲区（4位7段码）
    display_buf DB 0FFH, 0FFH, 0FFH, 0FFH
    
    ; ===== 时间存储 =====
    ; 当前计时值 [MM_H, MM_L, SS_H, SS_L]
    time_buf DB 0, 0, 0, 0
    
    ; 用户设定的上限值 [MM_H, MM_L, SS_H, SS_L]
    limit_buf DB 0, 0, 0, 0
    
    ; 状态标志字节
    ; bit 0: 计时运行标志 (1=运行, 0=停止)
    ; bit 1: 暂停标志 (1=已暂停, 0=继续)
    ; bit 2: 输入模式标志 (1=输入限制值, 0=计时模式)
    ; bit 3-7: 预留
    status_flag DB 00000100B  ; 初始化为输入模式
    
    ; ===== 输入相关 =====
    ; 输入数字缓冲区
    input_buf DB 0, 0
    input_count DB 0  ; 已输入的数字个数 (0-2)
    
    ; ===== 8254定时器预分频 =====
    timer_count DB 0  ; 用于产生精确的1秒中断
    
    ; ===== 7段码查找表 =====
    seg7_table:
        DB 03FH    ; 0: 0011 1111
        DB 06H     ; 1: 0000 0110
        DB 05BH    ; 2: 0101 1011
        DB 04FH    ; 3: 0100 1111
        DB 66H     ; 4: 0110 0110
        DB 6DH     ; 5: 0110 1101
        DB 7DH     ; 6: 0111 1101
        DB 07H     ; 7: 0000 0111
        DB 7FH     ; 8: 0111 1111
        DB 6FH     ; 9: 0110 1111
        
    ; 键盘映射表（返回0FFH表示无效）
    key_map DB 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0FFH, 0FFH, 0FFH, 0FFH, 0FFH, 0FFH
    
DATASEG ENDS

CODESEG SEGMENT PUBLIC
ASSUME CS:CODESEG, DS:DATASEG

;===============================================================================
; 硬件端口地址定义（根据实际硬件调整）
;===============================================================================
; 8255 PPI端口
PPI_A      EQU 20H      ; A端口（PA0-PA3: 列选; PA4-PA7: 行输入）
PPI_B      EQU 21H      ; B端口（PB0-PB7: 数码管段码输出）
PPI_C      EQU 22H      ; C端口（PC0-PC3: 位选; PC4-PC7: 控制）
PPI_CTRL   EQU 23H      ; 控制端口

; 8254定时器端口
TIMER_0    EQU 30H      ; 计数器0
TIMER_1    EQU 31H      ; 计数器1
TIMER_2    EQU 32H      ; 计数器2
TIMER_CTRL EQU 33H      ; 控制字端口

; 8259中断控制器端口
IRQ_CTRL_A EQU 40H      ; ICW和OCW1
IRQ_CTRL_B EQU 41H      ; OCW2/OCW3

; 键盘代码定义
KEY_0      EQU 0
KEY_1      EQU 1
KEY_2      EQU 2
KEY_3      EQU 3
KEY_4      EQU 4
KEY_5      EQU 5
KEY_6      EQU 6
KEY_7      EQU 7
KEY_8      EQU 8
KEY_9      EQU 9
KEY_A      EQU 0AH      ; 启动/停止
KEY_B      EQU 0BH      ; 暂停/继续
KEY_C      EQU 0CH      ; 退出

;===============================================================================
; MAIN - 主程序入口
;===============================================================================
MAIN:
    ; 初始化数据段寄存器
    MOV AX, DATASEG
    MOV DS, AX
    
    ; 初始化硬件
    CALL INIT_8255
    CALL INIT_8254
    CALL INIT_8259
    
    ; 清空所有显示
    CALL CLEAR_DISPLAY
    
    ; 跳转到主循环
    JMP MAIN_LOOP

;===============================================================================
; INIT_8255 - 初始化8255并行接口
;===============================================================================
INIT_8255:
    PUSH AX
    
    ; 配置8255为模式0
    ; Port A: 输入（键盘行输入）
    ; Port B: 输出（数码管段码）
    ; Port C: 输出（位选和控制信号）
    MOV AL, 10010010B  ; 控制字：A输入, B输出, C输出
    OUT PPI_CTRL, AL
    
    POP AX
    RET

;===============================================================================
; INIT_8254 - 初始化8254定时器（1秒中断）
;===============================================================================
INIT_8254:
    PUSH AX
    
    ; 配置计数器0：方式3（方波发生器），16位计数，二进制计数
    ; 中断频率应为1Hz，用于产生1秒中断
    MOV AL, 00110110B  ; 控制字：计数器0, 方式3, 16位, 二进制
    OUT TIMER_CTRL, AL
    
    ; 设置计数值（具体值取决于时钟频率）
    ; 假设时钟频率为2MHz，计数值为2000000
    ; 低字节
    MOV AL, 80H
    OUT TIMER_0, AL
    ; 高字节
    MOV AL, 84H
    OUT TIMER_0, AL
    
    POP AX
    RET

;===============================================================================
; INIT_8259 - 初始化8259中断控制器
;===============================================================================
INIT_8259:
    PUSH AX
    
    ; 初始化命令字1 (ICW1)：边缘触发，需要ICW4
    MOV AL, 00010001B
    OUT IRQ_CTRL_A, AL
    
    ; 初始化命令字2 (ICW2)：中断向量基地址
    MOV AL, 20H        ; 中断向量从0x20开始
    OUT IRQ_CTRL_B, AL
    
    ; 初始化命令字3 (ICW3)：级联配置
    MOV AL, 00000100B
    OUT IRQ_CTRL_B, AL
    
    ; 初始化命令字4 (ICW4)：8086模式
    MOV AL, 00000001B
    OUT IRQ_CTRL_B, AL
    
    ; 操作命令字1 (OCW1)：中断屏蔽，仅启用IRQ6
    MOV AL, 10111111B  ; bit6=0表示启用IRQ6
    OUT IRQ_CTRL_B, AL
    
    STI                ; 全局启用中断
    
    POP AX
    RET

;===============================================================================
; CLEAR_DISPLAY - 清空所有数码管显示
;===============================================================================
CLEAR_DISPLAY:
    PUSH AX
    PUSH BX
    
    ; 填充0FFH到显示缓冲区（0xFF表示关闭该数码管）
    MOV BX, OFFSET display_buf
    MOV BYTE PTR [BX+0], 0FFH
    MOV BYTE PTR [BX+1], 0FFH
    MOV BYTE PTR [BX+2], 0FFH
    MOV BYTE PTR [BX+3], 0FFH
    
    ; 实际刷新显示
    CALL REFRESH_DISPLAY
    
    POP BX
    POP AX
    RET

;===============================================================================
; REFRESH_DISPLAY - 刷新数码管显示
;===============================================================================
REFRESH_DISPLAY:
    PUSH AX
    PUSH BX
    PUSH CX
    
    MOV BX, OFFSET display_buf
    MOV CX, 4          ; 4个数码管位
    XOR AL, AL         ; 位选计数器
    
REFRESH_LOOP:
    ; 读取该位的段码
    MOV AH, [BX]
    
    ; 输出段码到8255 B端口
    MOV AL, AH
    OUT PPI_B, AL
    
    ; 设置位选信号（通过8255 A端口的低4位）
    MOV AL, CL
    OUT PPI_A, AL
    
    ; 显示时间延迟（约1-2ms扫描周期）
    CALL DELAY_SCAN
    
    ; 移到下一位
    INC BX
    DEC CL
    TEST CL, CL
    JNZ REFRESH_LOOP
    
    POP CX
    POP BX
    POP AX
    RET

;===============================================================================
; DELAY_SCAN - 短延迟（用于显示扫描）
;===============================================================================
DELAY_SCAN:
    PUSH AX
    PUSH CX
    
    MOV CX, 100        ; 循环计数
DELAY_SCAN_LOOP:
    NOP
    NOP
    LOOP DELAY_SCAN_LOOP
    
    POP CX
    POP AX
    RET

;===============================================================================
; MAIN_LOOP - 主程序循环
;===============================================================================
MAIN_LOOP:
    PUSH AX
    
LOOP_START:
    ; 检查当前状态
    MOV AL, status_flag
    
    ; 检查是否在输入模式
    TEST AL, 00000100B
    JNZ HANDLE_INPUT_MODE
    
    ; 否则在计时模式
    JMP HANDLE_TIMING_MODE
    
HANDLE_INPUT_MODE:
    ; 等待输入上限值
    CALL SCAN_KEYBOARD_INPUT
    TEST AL, AL        ; AL=0表示无按键
    JZ LOOP_START
    
    ; 处理输入
    CMP AL, KEY_A      ; A键启动
    JE START_TIMING
    
    CMP AL, KEY_C      ; C键退出
    JE PROGRAM_EXIT
    
    ; 数字键输入
    CMP AL, 9
    JA LOOP_START      ; 无效按键
    
    ; 保存数字输入
    CALL PROCESS_DIGIT_INPUT
    
    JMP LOOP_START
    
HANDLE_TIMING_MODE:
    ; 刷新显示
    CALL REFRESH_DISPLAY
    
    ; 检查按键
    CALL SCAN_KEYBOARD_INPUT
    TEST AL, AL
    JZ LOOP_START
    
    ; 检查是A键（停止）
    CMP AL, KEY_A
    JE STOP_TIMING
    
    ; 检查是B键（暂停/继续）
    CMP AL, KEY_B
    JE TOGGLE_PAUSE
    
    ; 检查是C键（退出）
    CMP AL, KEY_C
    JE PROGRAM_EXIT
    
    JMP LOOP_START
    
START_TIMING:
    ; 验证是否输入了限制值
    CMP input_count, 0
    JE LOOP_START
    
    ; 清空计时值
    MOV AX, OFFSET time_buf
    MOV [AX+0], BYTE 0
    MOV [AX+1], BYTE 0
    MOV [AX+2], BYTE 0
    MOV [AX+3], BYTE 0
    
    ; 更改状态：关闭输入模式，启用计时模式
    MOV AL, status_flag
    AND AL, 11111011B  ; 清除输入标志(bit2)
    OR AL, 00000001B   ; 设置运行标志(bit0)
    MOV status_flag, AL
    
    JMP LOOP_START
    
STOP_TIMING:
    ; 停止计时，返回输入模式
    MOV AL, status_flag
    AND AL, 11111101B  ; 清除运行标志(bit0)
    OR AL, 00000100B   ; 设置输入标志(bit2)
    MOV status_flag, AL
    
    ; 重置输入
    MOV input_count, 0
    
    ; 清空显示
    CALL CLEAR_DISPLAY
    
    JMP LOOP_START
    
TOGGLE_PAUSE:
    ; 切换暂停标志(bit1)
    MOV AL, status_flag
    XOR AL, 00000010B
    MOV status_flag, AL
    
    JMP LOOP_START
    
PROGRAM_EXIT:
    ; 清空显示
    CALL CLEAR_DISPLAY
    
    ; 禁用中断
    CLI
    
    ; 返回/退出
    POP AX
    RET

;===============================================================================
; SCAN_KEYBOARD_INPUT - 扫描键盘并返回按键代码
; 返回值：AL = 按键代码（0-9, 0AH, 0BH, 0CH）或0表示无按键
;===============================================================================
SCAN_KEYBOARD_INPUT:
    PUSH BX
    PUSH CX
    PUSH DX
    
    XOR DL, DL         ; 结果寄存器初始化为0
    
    ; 对4列进行扫描
    MOV BX, 0          ; 列计数器
    
SCAN_COL_LOOP:
    CMP BX, 4
    JGE SCAN_DONE
    
    ; 输出列选信号
    MOV AL, BL
    OUT PPI_A, AL
    
    ; 延迟等待信号稳定
    CALL DELAY_SCAN
    
    ; 读取行输入
    IN AL, PPI_A
    AND AL, 0FH        ; 取低4位（但实际应该是高4位，这里需要调整）
    TEST AL, AL
    JZ NEXT_COL
    
    ; 有按键被按下
    ; 计算按键编号：行号 * 4 + 列号
    MOV CX, 0
    
FIND_ROW:
    CMP CX, 4
    JGE SCAN_COL_NEXT
    
    BT AX, CX          ; 测试第CX位
    JNC FIND_ROW_CONT
    
    ; 找到按键行
    MOV DL, BL
    SHL DL, 2
    ADD DL, CL
    
    ; 获取键值
    MOV BX, OFFSET key_map
    MOVZX BX, DL
    MOV DL, [BX]
    
    JMP SCAN_DONE
    
FIND_ROW_CONT:
    INC CX
    JMP FIND_ROW
    
SCAN_COL_NEXT:
NEXT_COL:
    INC BX
    JMP SCAN_COL_LOOP
    
SCAN_DONE:
    MOV AL, DL
    
    POP DX
    POP CX
    POP BX
    RET

;===============================================================================
; PROCESS_DIGIT_INPUT - 处理数字输入
; 入口：AL = 数字 (0-9)
;===============================================================================
PROCESS_DIGIT_INPUT:
    PUSH AX
    PUSH BX
    
    ; 检查是否已输入2位
    CMP input_count, 2
    JGE INPUT_FULL
    
    ; 保存数字
    MOV BX, OFFSET input_buf
    ADD BX, input_count
    MOV [BX], AL
    INC input_count
    
    ; 转换为7段码并显示
    MOVZX AX, AL
    CALL DIGIT_TO_7SEG
    
    MOV BX, OFFSET display_buf
    ADD BX, input_count
    DEC BX              ; 调整索引
    MOV [BX], AL
    
    ; 更新上限值
    MOV BX, OFFSET limit_buf
    ADD BX, input_count
    DEC BX
    MOV [BX], AL
    
    CALL REFRESH_DISPLAY
    
INPUT_FULL:
    POP BX
    POP AX
    RET

;===============================================================================
; DIGIT_TO_7SEG - 十进制数字转7段码
; 入口：AL = 数字 (0-9)
; 出口：AL = 7段码
;===============================================================================
DIGIT_TO_7SEG:
    PUSH BX
    
    MOV BX, OFFSET seg7_table
    ADD BX, AX         ; 索引到表中
    MOV AL, [BX]
    
    POP BX
    RET

;===============================================================================
; TIME_INCREMENT - 时间加1秒（在中断处理程序中调用）
; 将time_buf中的时间增加1秒，处理进位
;===============================================================================
TIME_INCREMENT:
    PUSH AX
    PUSH BX
    
    MOV BX, OFFSET time_buf
    
    ; 秒低位加1
    ADD BYTE PTR [BX+3], 1
    CMP BYTE PTR [BX+3], 10
    JL TIME_INC_DONE
    
    ; 秒低位进位
    MOV BYTE PTR [BX+3], 0
    ADD BYTE PTR [BX+2], 1
    CMP BYTE PTR [BX+2], 6   ; 秒高位6表示60秒
    JL TIME_INC_DONE
    
    ; 秒进位到分
    MOV BYTE PTR [BX+2], 0
    ADD BYTE PTR [BX+1], 1
    CMP BYTE PTR [BX+1], 10
    JL TIME_INC_DONE
    
    ; 分低位进位
    MOV BYTE PTR [BX+1], 0
    ADD BYTE PTR [BX], 1
    
TIME_INC_DONE:
    POP BX
    POP AX
    RET

;===============================================================================
; CHECK_LIMIT_REACHED - 检查是否达到时间限制
; 如果达到限制，执行闪烁并返回初始状态
;===============================================================================
CHECK_LIMIT_REACHED:
    PUSH AX
    PUSH BX
    
    MOV BX, OFFSET time_buf
    MOV AL, [BX]       ; 当前分钟高位
    
    MOV BX, OFFSET limit_buf
    CMP AL, [BX]       ; 与限制分钟高位比较
    JL LIMIT_NOT_REACHED
    
    JG LIMIT_REACHED   ; 已超过
    
    ; 分钟相同，检查分钟低位
    MOV BX, OFFSET time_buf
    MOV AL, [BX+1]
    
    MOV BX, OFFSET limit_buf
    CMP AL, [BX+1]
    JL LIMIT_NOT_REACHED
    
    JG LIMIT_REACHED   ; 已超过
    
    ; 分钟相同，检查秒钟
    MOV BX, OFFSET time_buf
    MOV AL, [BX+3]
    
    MOV BX, OFFSET limit_buf
    CMP AL, [BX+3]
    JL LIMIT_NOT_REACHED
    
LIMIT_REACHED:
    ; 执行闪烁显示
    CALL BLINK_AND_RESET
    
LIMIT_NOT_REACHED:
    POP BX
    POP AX
    RET

;===============================================================================
; BLINK_AND_RESET - 闪烁3次并重置状态
;===============================================================================
BLINK_AND_RESET:
    PUSH AX
    PUSH CX
    
    MOV CL, 3          ; 闪烁3次
    
BLINK_LOOP:
    ; 清空显示
    CALL CLEAR_DISPLAY
    CALL DELAY_1SEC
    
    ; 显示时间
    CALL DISPLAY_TIME
    CALL DELAY_1SEC
    
    LOOP BLINK_LOOP
    
    ; 返回初始状态
    MOV status_flag, 00000100B  ; 回到输入模式
    MOV input_count, 0
    
    CALL CLEAR_DISPLAY
    
    POP CX
    POP AX
    RET

;===============================================================================
; DISPLAY_TIME - 显示当前计时值
;===============================================================================
DISPLAY_TIME:
    PUSH AX
    PUSH BX
    
    ; 获取并显示分钟高位
    MOV BX, OFFSET time_buf
    MOV AL, [BX+0]
    CALL DIGIT_TO_7SEG
    MOV BX, OFFSET display_buf
    MOV [BX+0], AL
    
    ; 获取并显示分钟低位
    MOV BX, OFFSET time_buf
    MOV AL, [BX+1]
    CALL DIGIT_TO_7SEG
    MOV BX, OFFSET display_buf
    MOV [BX+1], AL
    
    ; 获取并显示秒钟高位
    MOV BX, OFFSET time_buf
    MOV AL, [BX+2]
    CALL DIGIT_TO_7SEG
    MOV BX, OFFSET display_buf
    MOV [BX+2], AL
    
    ; 获取并显示秒钟低位
    MOV BX, OFFSET time_buf
    MOV AL, [BX+3]
    CALL DIGIT_TO_7SEG
    MOV BX, OFFSET display_buf
    MOV [BX+3], AL
    
    POP BX
    POP AX
    RET

;===============================================================================
; DELAY_1SEC - 延迟约1秒
;===============================================================================
DELAY_1SEC:
    PUSH AX
    PUSH CX
    
    MOV CX, 1000       ; 外层循环
DELAY_1SEC_OUTER:
    CALL DELAY_1MS
    LOOP DELAY_1SEC_OUTER
    
    POP CX
    POP AX
    RET

;===============================================================================
; DELAY_1MS - 延迟约1毫秒
;===============================================================================
DELAY_1MS:
    PUSH CX
    
    MOV CX, 100        ; 内层循环
DELAY_1MS_LOOP:
    NOP
    NOP
    NOP
    LOOP DELAY_1MS_LOOP
    
    POP CX
    RET

;===============================================================================
; 中断处理程序 - IRQ6 (定时器中断，1秒周期)
;===============================================================================
PUBLIC IRQ6_HANDLER

IRQ6_HANDLER:
    PUSH AX
    PUSH BX
    PUSH DS
    
    MOV AX, DATASEG
    MOV DS, AX
    
    ; 检查是否在计时模式且正在运行
    MOV AL, status_flag
    TEST AL, 00000001B ; 检查运行标志
    JZ IRQ_EXIT
    
    ; 检查是否暂停
    TEST AL, 00000010B
    JNZ IRQ_EXIT
    
    ; 执行时间增加
    CALL TIME_INCREMENT
    
    ; 检查是否达到限制
    CALL CHECK_LIMIT_REACHED
    
    ; 更新显示
    CALL DISPLAY_TIME
    
IRQ_EXIT:
    ; 发送EOI（中断结束）信号给8259
    MOV AL, 20H
    OUT IRQ_CTRL_A, AL
    
    POP DS
    POP BX
    POP AX
    IRET

CODESEG ENDS
END MAIN
