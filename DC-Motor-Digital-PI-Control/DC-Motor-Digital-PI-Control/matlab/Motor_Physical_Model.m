clear; clc; close all;
V=12; N=90; n0=110; I0=0.12; Istall=2.3; tau=0.50;
R=V/Istall;
omega0=n0*N*2*pi/60;
Ke=(V-R*I0)/omega0; Kt=Ke;
B=Kt*I0/omega0;
J=tau*(B+Kt*Ke/R);
fprintf('R=%.6g ohm, Ke=%.6g, Kt=%.6g, B=%.6g, J=%.6g\n',R,Ke,Kt,B,J);
Gp=tf(1,[J B]); % Torque-to-motor-shaft angular speed
Gm=tf(Kt,[R*J R*B+Kt*Ke]); % Voltage-to-angular speed, L neglected
Gphysical=Gm*60/(2*pi*N)*V/255;
G=tf(0.4706,[0.50 1]);
figure; step(150*Gphysical,150*G,5); grid on;
legend('Datasheet-based','Experimental'); ylabel('RPM');
title('Physical and identified models at PWM 150');
