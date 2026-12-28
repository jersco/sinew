#!/bin/sh
export PATH=/Users/jeremysco/Code/vein:/Users/jeremysco/.blood/bin:$PATH
W=/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode
R=/Users/jeremysco/.t3/scratch/2026-12-28-we-re-gonna-build-a-2eec9701
rsync -a --delete $R/sinew/foundry/ $W/fw/foundry/
rsync -a --delete $R/sinew/foundry_cli/ $W/fw/foundry_cli/
cd $W/fw && blood build foundry_cli.main -o $W/fw/foundry_cli_bin --all-errors 2>&1 | tail -30
