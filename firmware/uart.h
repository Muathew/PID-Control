#ifndef UART_H
#define UART_H

#include <stdio.h>
#include <stdint.h>

void uart_init(uint32_t baud);
int uart_putchar(char c, FILE *stream);
int uart_getchar(FILE *stream);
int uart_available(void);

#endif