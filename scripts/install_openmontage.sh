#!/bin/sh
set -eu
lock="vendor/openmontage.lock.json"
echo "OpenMontage stays isolated under vendor/OpenMontage. Pin a reviewed commit in $lock before install."
python3 -c 'import json; d=json.load(open("vendor/openmontage.lock.json")); assert not d["pin_required_before_install"], "set reviewed commit and pin_required_before_install=false"'
commit=$(python3 -c 'import json; print(json.load(open("vendor/openmontage.lock.json"))["ref"])')
git clone --filter=blob:none --no-checkout https://github.com/calesthio/OpenMontage.git vendor/OpenMontage
git -C vendor/OpenMontage checkout "$commit"
