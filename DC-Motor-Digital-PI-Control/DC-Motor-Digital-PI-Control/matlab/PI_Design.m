clear; clc; close all;
% Identified PWM-to-output-shaft-RPM plant
G = tf(0.4706,[0.5 1]);
Ts = 0.02; Kp = 1.9317; Ki = 4.6041;
C = pid(Kp,Ki);
Gz = c2d(G,Ts,'zoh');
Cz = c2d(C,Ts,'tustin');
Tz = feedback(Cz*Gz,1);
disp(Gz); disp(Cz); disp(pole(Tz));
disp(stepinfo(50*Tz));
figure; step(50*Tz,5); grid on;
title('Ideal discrete-time PI speed response'); ylabel('RPM');
% This linear simulation does not include saturation or reversal delays.
t = (0:Ts:45)';
r = 30*(t>=2 & t<12)+50*(t>=12 & t<22)+70*(t>=22 & t<32)+30*(t>=32 & t<42);
y = lsim(Tz,r,t);
figure; stairs(t,r,'k--'); hold on; plot(t,y,'b'); grid on;
xlabel('Time (s)'); ylabel('Speed (RPM)'); legend('Reference','Simulation');
