clear; clc; close all;
base=fileparts(fileparts(mfilename('fullpath')));
A=readtable(fullfile(base,'data','open_loop.csv'));
figure; plot(A.pwm,A.rpm_corrected_cpr1007_7,'o-','LineWidth',1.5); grid on;
xlabel('PWM'); ylabel('Corrected speed (RPM)'); title('Measured open-loop characteristic');
fprintf('Maximum measured speed: %.2f RPM\n',max(A.rpm_corrected_cpr1007_7));
