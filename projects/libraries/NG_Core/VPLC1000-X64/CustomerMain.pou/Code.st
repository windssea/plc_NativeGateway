ScanCount := ScanCount + ULINT#1;

IF Counter >= UDINT#10000 THEN
    Counter := UDINT#1;
ELSE
    Counter := Counter + UDINT#1;
END_IF;

Temperature := REAL#20.0 + UDINT_TO_REAL(Counter MOD UDINT#60);
HighTemperature := Temperature >= REAL#65.0;
