
#include "pid.h"

void pid_init(PID_Controller *pid, float kp, float ki, float kd, float t) {
    pid->Kp = kp;
    pid->Ki = ki;
    pid->Kd = kd;
    pid->T = t;
    pid->integrator = 0.0f;
    pid->prevError = 0.0f;
    pid->limMin = 0.0f;
    pid->limMax = 255.0f; // Limit to 8-bit PWM
}

int pid_compute(PID_Controller *pid, float setpoint, float measurement) {
    float error = setpoint - measurement;
    float proportional = pid->Kp * error;

    pid->integrator += 0.5f * pid->Ki * pid->T * (error + pid->prevError);

    // Anti-windup
    if (pid->integrator > pid->limMax) pid->integrator = pid->limMax;
    if (pid->integrator < pid->limMin) pid->integrator = pid->limMin;

    float derivative = pid->Kd * (error - pid->prevError) / pid->T;
    float output = proportional + pid->integrator + derivative;

    // Clamp Output
    if (output > pid->limMax) output = pid->limMax;
    if (output < pid->limMin) output = pid->limMin;

    pid->prevError = error;

    return (int)output;
}