#include "config.h"
#include "timer.h"

volatile uint8_t pid_tick_flag = 0;

void timer1_init(void) {
    // Configure Timer1 for CTC Mode
    TCCR1B |= _BV(WGM12);

    // Prescaler 64
    TCCR1B |= _BV(CS11) | _BV(CS10);

    // Target: 100Hz (10ms)
    // 12,000,000 / 64 / 100 - 1 = 1874
    OCR1A = 1874;

    // Enable Interrupt
    TIMSK1 |= _BV(OCIE1A);
}

ISR(TIMER1_COMPA_vect) {
    pid_tick_flag = 1;
}