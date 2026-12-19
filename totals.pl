#!/usr/bin/env perl
use strict;
use warnings;

my $NUM = qr/^-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?$/;

my $file = shift // 'trace.log';
open my $fh, '<', $file or die "$0: $file: $!\n";

my (%s, $bad);

while (my $line = <$fh>) {
    chomp $line;
    next if $line =~ /^\s*(?:#|$)/;

    my @f = split ' ', $line;
    unless (@f >= 12) { $bad++; next }

    # 0:ts 1:endpoint 2:requested 3:served 4:tok_in 5:tok_out 6:status
    # 7:time 8:cost_in 9:cost_out 10:rin 11:rout
    my ($ep, $req, $got, @n) = @f[1 .. 11];
    s/[\$,]//g for @n;
    if (grep { !/$NUM/ } @n) { $bad++; next }
    my ($in, $out, $st, $t, $cin, $cout, $rin, $rout) = @n;

    # group by endpoint + requested->served: routed requests are NOT folded in
    my $key = $req eq $got ? "$ep/$req" : "$ep/$req->$got";

    my $r = $s{$key} //= { n => 0, ok => 0, map { $_ => 0 }
                           qw(in out t c rin rout) };
    $r->{n}++;
    $r->{ok}++ if $st == 200;
    $r->{in}   += $in;
    $r->{out}  += $out;
    $r->{t}    += $t;
    $r->{c}    += $cin + $cout;
    $r->{rin}  += $rin;
    $r->{rout} += $rout;
}
close $fh;

die "$0: no usable rows in $file (skipped $bad)\n" unless %s;

printf "%-34s %5s %10s %10s %8s %8s %10s %12s %8s %8s\n",
    qw(ENDPOINT/MODEL N AVG_IN AVG_OUT OK% ERR% AVG_TIME AVG_$ AVG_RIN AVG_ROUT);

for my $k (sort { $s{$b}{c}/$s{$b}{n} <=> $s{$a}{c}/$s{$a}{n} || $a cmp $b }
           keys %s) {
    my $r   = $s{$k};
    my $n   = $r->{n};
    my $okp = 100 * $r->{ok} / $n;
    printf "%-34s %5d %10.1f %10.1f %7.1f%% %7.1f%% %9.3fs \$%11.6f %7.3f %7.3f\n",
        $k, $n, $r->{in}/$n, $r->{out}/$n, $okp, 100 - $okp,
        $r->{t}/$n, $r->{c}/$n, $r->{rin}/$n, $r->{rout}/$n;
}

