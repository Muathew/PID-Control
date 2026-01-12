#include "config.h"
#include "uart.h"

//#define BAUD 57600
//#include <util/setbaud.h>

// Setup stream pointers for printf
FILE uart_output = FDEV_SETUP_STREAM(uart_putchar, NULL, _FDEV_SETUP_WRITE);
FILE uart_input = FDEV_SETUP_STREAM(NULL, uart_getchar, _FDEV_SETUP_READ);

void uart_init(uint32_t baud) {
    // Calculate UBRR manually
    // Formula: (F_CPU / (16 * baud)) - 1
    // We use 16UL to force 32-bit math so it doesn't overflow
    uint16_t ubrr_value = (uint16_t)((F_CPU / (16UL * baud)) - 1);

    //Set Baud Rate Registers
    UBRR0H = (uint8_t)(ubrr_value >> 8);
    UBRR0L = (uint8_t)ubrr_value;

    //Enable Receiver and Transmitter
    UCSR0B = _BV(RXEN0) | _BV(TXEN0);
    
    //Set frame: 8data, 1stop bit
    UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);

    //Redirect Standard IO
    stdout = &uart_output;
    stdin  = &uart_input;
}

int uart_putchar(char c, FILE *stream) {
    if (c == '\n') {
        uart_putchar('\r', stream);
    }
    loop_until_bit_is_set(UCSR0A, UDRE0);
    UDR0 = c;
    return 0;
}

int uart_getchar(FILE *stream) {
    loop_until_bit_is_set(UCSR0A, RXC0);
    return UDR0;
}

int uart_available(void) {
    return (UCSR0A & _BV(RXC0));
}