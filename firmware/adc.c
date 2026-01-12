#include "config.h"
#include "adc.h"

void adc_init(void) {
    // Set PA1 as input (Was PA0)
    DDRA &= ~_BV(PA1);

    // AVCC reference, Channel 1 (MUX0 set to 1)
    // REFS0 = AVCC Reference
    // MUX0  = Select ADC Channel 1
    ADMUX = _BV(REFS0) | _BV(MUX0); 

    // Enable ADC, Prescaler = 128
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1) | _BV(ADPS0);
}
uint16_t adc_read(void) {
    // Start Conversion
    ADCSRA |= _BV(ADSC);

    // Wait for completion
    loop_until_bit_is_clear(ADCSRA, ADSC);

    // Return result
    return ADC;
}