# Finite S1-R4 review plan (frozen before implementation review)
Exact4be3ab650e1322777d8734e5ac7ec587caf96800. Lead D10 applies: certainly-whole sentences must remain evidence independently of extraction; ambiguous cut tails/ellipsis may be excluded. No extra release gate.
1. RealHTTP/WebRouter R3-F1 searchCEO DanaRuiz/extractpermanent429: known validservedcitation,terminal<=10s,spend<=80. Successfulextract control; first/three429 at0.95s. Each scenario bounded30s.
2. D10 coverage: certainly-ended unpunctuated line followed by newline; earlier whole sentence lengths299,300,301,499,500;501 outside citationlimit; fullsearchsupport+successfulnonsupportextract; cuttail/ellipsis negatives plus successfulextractcontrol;headernegative. Expected values independently asserted using AppendixA before execution;ambiguity classification follows D10.
3. Requested regression F1all500;CPU2/mem3GiB50distinctbuilds delay0/.9;harnessstage1;12sampleepoch0 sorted accuracy/cost436/69. Reuse unchanged product and fixedbaseline.
4. Inspect changed evidence path, demonstrate sensitivity on a passing newlychangedrule by a disposable behavioral fault. Commit single exactSHA verdict plus reproducible drivers/measurements,offlinecheck,cleanup. Stop after finite checks or leadwithdrawal.

Length/line fixtures include final sentences with an explicit preserved trailing newline at299/300/500chars, plus earlier sentences299/300/301/499/500/501; this distinguishes certainly shown line-end from an ambiguous snippet tail.
