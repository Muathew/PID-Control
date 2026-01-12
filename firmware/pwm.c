#include "config.h"
#include "pwm.h"

void pwm_init(void) {
    // Set PB3 (OC0A) as output
    DDRB |= _BV(PB3);

    // Fast PWM Mode, Non-Inverting on OC0A
    TCCR0A = _BV(COM0A1) | _BV(WGM01) | _BV(WGM00);

    // No Prescaler (Fastest frequency ~47kHz)
    TCCR0B = _BV(CS00);
}

void pwm_set_duty(uint8_t duty) {
    OCR0A = duty;
}