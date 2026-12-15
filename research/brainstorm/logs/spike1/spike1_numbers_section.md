## [SPIKE1] Every-window dataset, 26 coins, weekly and overall normals: one row per coin and 5-minute clock window, own measures, norms, state tag, start label

Design: research/brainstorm/SPIKE1_DATASET_DESIGN.md. Code: spike1_wallet_bins.py, spike1_build.py, spike1_run.sh (payload sha 249b0bfd7fc9a3e7c739dfe03eaf2b645a9ef2513d234cc0ad59ca0ae2937c35).
Outputs: s3://pair-trading-hl-289869684922/brainstorm/spike1/{weekly,overall}/<coin>_spike1_<norm>.parquet; wallet_bins/; logs/. Printed by research/brainstorm/spike1_numbers_gen.py.
Receipt columns: built / file = starts built and in coins26/out/<coin>_episodes_<norm>.csv; r2_off = ratio rows off at the starts; r3_off = wallet-vs-flow bins off; r4_off = wallets_before / top3_share_before off.

```
[SP1-GEN] WEEKLY: instance i-0e5b93664175dd2e7; run exit 0 at Sun Dec 13 05:45:53 UTC 2026; any coin failed 0
      coin      built       file     r2_off     r3_off     r4_off       rows      start in_episode    unusual     normal    no_norm       hole
      aero        187        187          0          0          0      97056        187      13277        391      75464       1934       5803
       apt        203        203          0          0          0     146016        203      14413        420     123150       1841       5989
      cake        226        226          0          0          0     146016        226      16046        445     121490       1840       5969
      comp        222        222          0          0          0     146016        222      15762        420     121745       1841       6026
       crv        261        261          0          0          0     146016        261      18531        548     118923       1841       5912
       ens        216        216          0          0          0     146016        216      15336        452     122255       1841       5916
     ethfi        206        206          0          0          0     146016        206      14626        412     122890       1841       6041
       fet        225        225          0          0          0     146016        225      15975        500     121515       1841       5960
     grass        284        284          0          0          0     146016        284      20164        520     117487       1841       5720
       inj        218        218          0          0          0     146016        218      15478        467     122159       1841       5853
     kbonk        272        272          0          0          0     146016        272      19312        567     118108       1841       5916
    kfloki        240        240          0          0          0     146016        240      17040        489     120504       1841       5902
       ldo        263        263          0          0          0     146016        263      18673        508     118882       1841       5849
       lit        173        173          0          0          0      85248        173      12283        385      64667       1826       5914
        op        199        199          0          0          0     146016        199      14129        394     123530       1841       5923
    pendle        217        217          0          0          0     146016        217      15407        535     122079       1841       5937
     pengu        249        249          0          0          0     146016        249      17679        532     119752       1841       5963
      pyth        206        206          0          0          0     146016        206      14626        423     122960       1841       5960
       spx        245        245          0          0          0     146016        245      17395        546     120192       1841       5797
    stable        199        199          0          0          0      89280        199      14129        312      66952       1856       5832
      strk        226        226          0          0          0     146016        226      16046        511     121634       1841       5758
     trump        288        288          0          0          0     146016        288      20448        423     117126       1841       5890
   virtual        249        249          0          0          0     146016        249      17679        475     119786       1841       5986
       wif        244        244          0          0          0     146016        244      17324        487     120310       1841       5810
      wlfi        228        228          0          0          0     120096        228      16188        344      95496       1889       5951
       zro        274        274          0          0          0     146016        274      19454        517     118066       1841       5864
     TOTAL       6020       6020          0          0          0    3604032       6020     427420      12023    2957122      48006     153441
wallet step: [SPW] days 507 (20250525 .. 20261013), coins 26, workers 16; streamed 9,147,343,189 bytes; coin-bins 3,591,320; 166 s; wrote /data/spike1/wal/wallets_<COIN>.parquet and wallet_days.txt

[SP1-GEN] OVERALL: instance i-0cae70a3fa9fa70a8; run exit 0 at Sun Dec 13 05:58:54 UTC 2026; any coin failed 0
      coin      built       file     r2_off     r3_off     r4_off       rows      start in_episode    unusual     normal    no_norm       hole
      aero        161        161          0          0          0      97056        161      11431        425      77458       1934       5647
       apt        190        190          0          0          0     146016        190      13490        387     124238       1841       5870
      cake        217        217          0          0          0     146016        217      15407        397     122293       1840       5862
      comp        196        196          0          0          0     146016        196      13916        321     123719       1841       6023
       crv        208        208          0          0          0     146016        208      14768        480     122863       1841       5856
       ens        160        160          0          0          0     146016        160      11360        321     126462       1841       5872
     ethfi        151        151          0          0          0     146016        151      10721        421     126845       1841       6037
       fet        259        259          0          0          0     146016        259      18389        493     119304       1841       5730
     grass        237        237          0          0          0     146016        237      16827        419     121113       1841       5579
       inj        189        189          0          0          0     146016        189      13419        446     124350       1841       5771
     kbonk        167        167          0          0          0     146016        167      11857        430     125822       1841       5899
    kfloki        129        129          0          0          0     146016        129       9159        361     128526       1841       6000
       ldo        184        184          0          0          0     146016        184      13064        412     124703       1841       5812
       lit        173        173          0          0          0      85248        173      12283        469      64671       1826       5826
        op        145        145          0          0          0     146016        145      10295        307     127550       1841       5878
    pendle        192        192          0          0          0     146016        192      13632        445     123989       1841       5917
     pengu        166        166          0          0          0     146016        166      11786        452     125809       1841       5962
      pyth        198        198          0          0          0     146016        198      14058        461     123657       1841       5801
       spx        112        112          0          0          0     146016        112       7952        283     129960       1841       5868
    stable         90         90          0          0          0      89280         90       6390        169      74786       1856       5989
      strk        251        251          0          0          0     146016        251      17821        548     120006       1841       5549
     trump        287        287          0          0          0     146016        287      20377        472     117265       1841       5774
   virtual        153        153          0          0          0     146016        153      10863        334     126858       1841       5967
       wif        108        108          0          0          0     146016        108       7668        224     130339       1841       5836
      wlfi         98         98          0          0          0     120096         98       6958        161     105028       1889       5962
       zro        347        347          0          0          0     146016        347      24637        743     112904       1841       5544
     TOTAL       4768       4768          0          0          0    3604032       4768     338528      10381    3050518      48006     151831
wallet step not run here: wallet bins already in S3 (507 days): reusing (written by the weekly run, i-0e5b93664175dd2e7)

```
