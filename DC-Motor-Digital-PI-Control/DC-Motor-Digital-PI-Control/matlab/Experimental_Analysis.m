clear; clc; close all;
base=fileparts(fileparts(mfilename('fullpath')));
Ts=0.02; G=tf(0.4706,[0.5 1]); C=pid(1.9317,4.6041);
Tz=feedback(c2d(C,Ts,'tustin')*c2d(G,Ts,'zoh'),1);
names={'test30','test50','test70','test_variable'};
for k=1:length(names)
    A=readtable(fullfile(base,'data','processed',[names{k} '.csv']));
    t=A.time_ms/1000; r=A.reference_rpm; y=A.measured_rpm; pwm=A.pwm;
    yf=movmean(y,5);
    % Start model at zero; logs begin at 20 ms.
    tSim=[0;t]; rSim=[0;r]; ys=lsim(Tz,rSim,tSim); ys=ys(2:end);
    figure('Name',names{k}); tiledlayout(2,1);
    nexttile; stairs(t,r,'k--'); hold on; plot(t,ys,'r','LineWidth',1.2); plot(t,yf,'b'); grid on;
    ylabel('Speed (RPM)'); legend('Reference','Linear simulation','Measured (5-sample mean)');
    nexttile; plot(t,pwm); grid on; ylim([0 255]); ylabel('PWM'); xlabel('Time (s)');
    if k<4
        ref=max(r); active=(t>=2 & t<12); ss=(t>=10 & t<12);
        aa=find(active); peak=max(yf(active));
        i10=find(active & yf>=0.1*ref,1); i90=find(active & yf>=0.9*ref,1);
        outside=find(active & abs(yf-ref)>0.02*ref,1,'last');
        settling=NaN;
        if isempty(outside), settling=0; elseif outside<aa(end), settling=t(outside+1)-2; end
        fprintf('%s: mean %.3f RPM, abs error %.3f, RMSE %.3f, rise %.2f s, settling %.2f s, overshoot %.2f%%, mean PWM %.2f\n',names{k},mean(y(ss)),abs(ref-mean(y(ss))),sqrt(mean((ref-y(ss)).^2)),t(i90)-t(i10),settling,100*max(0,peak-ref)/ref,mean(pwm(ss)));
    end
end
