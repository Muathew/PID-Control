#ifndef TIMER_H
#define TIMER_H

#include <stdint.h>

// Flag set by ISR every 10ms
extern volatile uint8_t pid_tick_flag;

void timer1_init(void);

#endif