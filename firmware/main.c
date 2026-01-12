#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <avr/interrupt.h>
#include "config.h"
#include "uart.h"
#include "adc.h"
#include "pwm.h"
#include "timer.h"
#include "pid.h"

// Default Gains
float kp = 1.0f;
float ki = 0.8f;
float kd = 0.0f;
float setpoint = 0.0f; // Controlled by PC

PID_Controller voltagePID;

// Serial Buffer
#define RX_BUFFER_SIZE 32
char rx_buffer[RX_BUFFER_SIZE];
uint8_t rx_index = 0;

/*void process_command(char *cmd) {
    // Expected format: "S,200,1.5,0.8,0.0"
    // S = Start char, Setpoint, Kp, Ki, Kd
    
    if (cmd[0] == 'S') {
        float new_sp, new_kp, new_ki, new_kd;
        // Parse the comma separated string
        // Note: sscanf can be heavy, simplified parsing is often better for AVR,
        // but for this example, we assume avr-libc sscanf is linked with float support.
        // If sscanf float is not enabled in linker options, use atof + strtok.
        
        char *token = strtok(cmd, ","); // 'S'
        token = strtok(NULL, ","); if(token) new_sp = atof(token);
        token = strtok(NULL, ","); if(token) new_kp = atof(token);
        token = strtok(NULL, ","); if(token) new_ki = atof(token);
        token = strtok(NULL, ","); if(token) new_kd = atof(token);

        setpoint = new_sp;
        pid_init(&voltagePID, new_kp, new_ki, new_kd, 0.01f);
        // Preserve integrator to avoid bumps? Optional. 
        // For now re-init resets integrator which is safer for big K changes.
    }
}*/

void process_command(char *cmd) {
    // 1. Handle Baud Rate Change: "B,115200"
    if (cmd[0] == 'B') {
        char *token = strtok(cmd, ","); // Gets 'B'
        token = strtok(NULL, ",");      // Gets the number
        
        if (token) {
            // Use atol (Array to Long) because 115200 is too big for a standard int
            uint32_t new_baud = atol(token);
            if (new_baud > 0) {
                uart_init(new_baud); // Re-initialize UART on the fly
            }
        }
        return; // Exit function so we don't try to process PID params
    }

    // 2. Handle Setpoint/PID: "S,200,1.5,..."
    if (cmd[0] == 'S') {
        float new_sp, new_kp, new_ki, new_kd;
        // Parse the comma separated string
        // Note: sscanf can be heavy, simplified parsing is often better for AVR,
        // but for this example, we assume avr-libc sscanf is linked with float support.
        // If sscanf float is not enabled in linker options, use atof + strtok.
        
        char *token = strtok(cmd, ","); // 'S'
        token = strtok(NULL, ","); if(token) new_sp = atof(token);
        token = strtok(NULL, ","); if(token) new_kp = atof(token);
        token = strtok(NULL, ","); if(token) new_ki = atof(token);
        token = strtok(NULL, ","); if(token) new_kd = atof(token);

        setpoint = new_sp;
        pid_init(&voltagePID, new_kp, new_ki, new_kd, 0.01f);
        // Preserve integrator to avoid bumps? Optional. 
        // For now re-init resets integrator which is safer for big K changes.
    }
}

int main(void) {
    uart_init(57600);
    pwm_init();
    adc_init();
    timer1_init();
    pid_init(&voltagePID, kp, ki, kd, 0.01f);

    sei(); 

    // Variables
    float current_volts = 0.0f;
    int pwm_out = 0;
    int print_counter = 0;

    while (1) {
        // --- 1. Read Serial Command (Non-blocking) ---
        if (uart_available()) {
            char c = uart_getchar(NULL);
            if (c == '\n' || c == '\r') {
                rx_buffer[rx_index] = '\0';
                if (rx_index > 0) process_command(rx_buffer);
                rx_index = 0;
            } else {
                if (rx_index < RX_BUFFER_SIZE - 1) {
                    rx_buffer[rx_index++] = c;
                }
            }
        }

        // --- 2. PID Loop (100Hz) ---
        if (pid_tick_flag) {
            pid_tick_flag = 0;

            current_volts = (float)adc_read();
            pwm_out = pid_compute(&voltagePID, setpoint, current_volts);
            pwm_set_duty((uint8_t)pwm_out);

            // --- 3. Telemetry ---
            // Send CSV format for Python: "DATA,Setpoint,Measured,PWM"
            print_counter++;
            if (print_counter >= 5) { // 20Hz updates to PC is plenty
                printf("DATA,%d,%d,%d\n", (int)setpoint, (int)current_volts, pwm_out);
                print_counter = 0;
            }
        }
    }
}