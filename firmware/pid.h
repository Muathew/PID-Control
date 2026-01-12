#ifndef PID_H
#define PID_H

typedef struct {
    float Kp;           
    float Ki;           
    float Kd;           
    float integrator;   
    float prevError;    
    float limMin;       
    float limMax;       
    float T;            
} PID_Controller;

void pid_init(PID_Controller *pid, float kp, float ki, float kd, float t);
int pid_compute(PID_Controller *pid, float setpoint, float measurement);

#endif