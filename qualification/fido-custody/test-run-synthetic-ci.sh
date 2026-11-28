#!/usr/bin/env bash
set -euo pipefail

test_forwarding_python_wrapper_is_rejected_without_execution() {
  local wrapper="$scratch_directory/forwarding-python"
  local marker="$scratch_directory/forwarding-python-ran"
  local result_file="$scratch_directory/forwarding-python-result.json"
  local output_file="$scratch_directory/forwarding-python.log"

  cat >"$wrapper" <<'SH'
#!/bin/sh
printf 'ran\n' >"$SACRYSTY_FORWARDING_WRAPPER_MARKER"
exec "$SACRYSTY_FORWARDING_WRAPPER_TARGET" "$@"
SH
  chmod +x "$wrapper"
  wrapper=$(realpath -- "$wrapper")

  if SACRYSTY_FORWARDING_WRAPPER_MARKER="$marker" \
    SACRYSTY_FORWARDING_WRAPPER_TARGET="$python_executable" \
    bash "$runner" "$source_root" "$result_file" "$(uname -m)" "$wrapper" \
    >"$output_file" 2>&1; then
    printf 'expected a forwarding Python wrapper to be rejected\n' >&2
    return 1
  fi
  grep -F \
    'selected Python executable must be a native ELF or Mach-O file' \
    "$output_file" >/dev/null
  if [[ -e $marker ]]; then
    printf 'rejected forwarding Python wrapper was executed\n' >&2
    return 1
  fi
  if [[ -e $result_file || -L $result_file ]]; then
    printf 'invalid Python selection unexpectedly changed the result path\n' >&2
    return 1
  fi
}

test_ambient_python_packages_are_excluded() {
  local ambient_root="$scratch_directory/ambient-python"
  local adapters_marker="$scratch_directory/ambient-adapters-ran"
  local conformance_marker="$scratch_directory/ambient-conformance-ran"
  local sitecustomize_marker="$scratch_directory/ambient-sitecustomize-ran"
  local result_file="$scratch_directory/ambient-python-result.json"
  local disposable_root="$scratch_directory/ambient-python-tmp"

  mkdir -p "$ambient_root/adapters" "$ambient_root/conformance" "$disposable_root"
  cat >"$ambient_root/sitecustomize.py" <<'PY'
import os
import pathlib

pathlib.Path(os.environ["SACRYSTY_SITECUSTOMIZE_MARKER"]).write_text(
    "ran", encoding="ascii"
)
PY
  cat >"$ambient_root/adapters/__init__.py" <<'PY'
import os
import pathlib

pathlib.Path(os.environ["SACRYSTY_ADAPTERS_MARKER"]).write_text(
    "ran", encoding="ascii"
)
PY
  cat >"$ambient_root/conformance/__init__.py" <<'PY'
import os
import pathlib

pathlib.Path(os.environ["SACRYSTY_CONFORMANCE_MARKER"]).write_text(
    "ran", encoding="ascii"
)
PY
  cp "$source_root/adapters/fido_custody.py" \
    "$ambient_root/adapters/fido_custody.py"
  cp "$source_root/conformance/test_support.py" \
    "$ambient_root/conformance/test_support.py"

  PYTHONPATH="$ambient_root" \
    SACRYSTY_ADAPTERS_MARKER="$adapters_marker" \
    SACRYSTY_CONFORMANCE_MARKER="$conformance_marker" \
    SACRYSTY_SITECUSTOMIZE_MARKER="$sitecustomize_marker" \
    TMPDIR="$disposable_root" \
    bash "$runner" "$source_root" "$result_file" "$(uname -m)" "$python_executable"

  local marker
  for marker in \
    "$adapters_marker" \
    "$conformance_marker" \
    "$sitecustomize_marker"; do
    if [[ -e $marker ]]; then
      printf 'ambient Python startup or package code ran: %s\n' "$marker" >&2
      return 1
    fi
  done

  assert_both_modes_passed "$result_file"
}

assert_both_modes_passed() {
  "$python_executable" -I -S -B - "$1" <<'PY'
import json
import pathlib
import sys

result = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["outcome"] == "passed"
assert result["checks"] == {"normal_exit": 0, "optimized_exit": 0}
PY
}

test_failed_preflight_invalidates_reused_results() {
  local output_file="$scratch_directory/reused-result-preflight.log"
  local regular_result="$scratch_directory/reused-regular.json"
  local symlink_result="$scratch_directory/reused-symlink.json"
  local symlink_target="$scratch_directory/reused-symlink-target"
  local symlink_expected="$scratch_directory/reused-symlink-expected"
  local hardlink_result="$scratch_directory/reused-hardlink.json"
  local hardlink_target="$scratch_directory/reused-hardlink-target"
  local hardlink_expected="$scratch_directory/reused-hardlink-expected"

  printf '{"outcome":"passed","stale":true}\n' >"$regular_result"
  if bash "$runner" "$root_directory" "$regular_result" x86_64 "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected a mismatched source revision to be rejected\n' >&2
    return 1
  fi
  grep -F \
    "source revision mismatch: expected $source_revision, observed $implementation_revision" \
    "$output_file" >/dev/null
  if [[ -e $regular_result || -L $regular_result ]]; then
    printf 'failed preflight retained a reused regular result\n' >&2
    return 1
  fi

  printf 'symlink target must remain unchanged\n' >"$symlink_target"
  printf 'symlink target must remain unchanged\n' >"$symlink_expected"
  ln -s "$symlink_target" "$symlink_result"
  if bash "$runner" "$root_directory" "$symlink_result" x86_64 "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected a mismatched source revision to be rejected\n' >&2
    return 1
  fi
  if [[ -e $symlink_result || -L $symlink_result ]]; then
    printf 'failed preflight retained a reused symbolic-link result\n' >&2
    return 1
  fi
  if ! cmp -s "$symlink_expected" "$symlink_target"; then
    printf 'failed preflight modified a symbolic-link target\n' >&2
    return 1
  fi

  printf 'hard-link target must remain unchanged\n' >"$hardlink_target"
  printf 'hard-link target must remain unchanged\n' >"$hardlink_expected"
  ln "$hardlink_target" "$hardlink_result"
  if bash "$runner" "$root_directory" "$hardlink_result" x86_64 "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected a mismatched source revision to be rejected\n' >&2
    return 1
  fi
  if [[ -e $hardlink_result || -L $hardlink_result ]]; then
    printf 'failed preflight retained a reused hard-link result\n' >&2
    return 1
  fi
  if ! cmp -s "$hardlink_expected" "$hardlink_target"; then
    printf 'failed preflight modified a hard-link target\n' >&2
    return 1
  fi
}

test_source_contained_storage() {
  local controlled_source="$scratch_directory/contained-result-source"
  local storage_root="$controlled_source"
  local expected_result="$scratch_directory/contained-result-expected"
  local existing_result missing_result
  local output_file="$scratch_directory/contained-result.log"
  local status_before status_after

  mkdir "$controlled_source"
  cp -R "$source_root/." "$controlled_source"
  if [[ $controlled_source -ef $scratch_directory/CONTAINED-RESULT-SOURCE ]]; then
    storage_root="$scratch_directory/CONTAINED-RESULT-SOURCE"
  fi
  test_checker_failure_propagation "$storage_root/adapters" \
    "TMPDIR must be outside the source checkout" "$controlled_source"

  existing_result="$storage_root/existing-result.json"
  missing_result="$storage_root/missing/result.json"
  printf '{"outcome":"passed","stale":true}\n' >"$existing_result"
  printf '{"outcome":"passed","stale":true}\n' >"$expected_result"
  status_before=$(git -C "$controlled_source" status --porcelain=v1 --untracked-files=all)

  if bash "$runner" "$controlled_source" "$existing_result" "$(uname -m)" "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected source-contained result storage to be rejected\n' >&2
    return 1
  fi
  grep -F \
    'result storage must be outside the synthetic source checkout' \
    "$output_file" >/dev/null
  if ! cmp -s "$expected_result" "$existing_result"; then
    printf 'invalid result request deleted or changed a source-contained file\n' >&2
    return 1
  fi

  if bash "$runner" "$controlled_source" "$missing_result" "$(uname -m)" "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected missing source-contained result storage to be rejected\n' >&2
    return 1
  fi
  grep -F \
    'result storage must be outside the synthetic source checkout' \
    "$output_file" >/dev/null
  if [[ -e ${missing_result%/*} ]]; then
    printf 'invalid result request created a directory in the source checkout\n' >&2
    return 1
  fi

  status_after=$(git -C "$controlled_source" status --porcelain=v1 --untracked-files=all)
  if [[ $status_after != "$status_before" ]]; then
    printf 'invalid result requests changed the controlled source checkout\n' >&2
    return 1
  fi
}

test_source_identity_rejection() {
  local output_file="$scratch_directory/source-identity-rejection.log"
  local result_file="$scratch_directory/source-identity-rejection.json"

  if bash "$runner" "$root_directory" "$result_file" x86_64 "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected a mismatched source revision to be rejected\n' >&2
    return 1
  fi
  grep -F \
    "source revision mismatch: expected $source_revision, observed $implementation_revision" \
    "$output_file" >/dev/null
}

test_implementation_blob_check() {
  local name=$1 state=$2
  local checkout="$scratch_directory/$name-$state"
  local relative_path="qualification/fido-custody/$name"
  local result_file="$checkout-result.json"
  local output_file="$checkout.log"
  local expected_message="implementation blob mismatch: $relative_path"
  local original replacement
  local -a arguments

  git -c advice.detachedHead=false clone --quiet --no-local --depth 1 -- "$root_directory" "$checkout"
  if [[ $state == replacement || $state == original ]]; then
    original=$(git -C "$checkout" rev-parse "HEAD:$relative_path")
    { cat "$checkout/$relative_path"; printf '\n'; } >"$checkout.variant"
    replacement=$(git -C "$checkout" hash-object -w -- "$checkout.variant")
    git -C "$checkout" replace "$original" "$replacement"
    if [[ $state == replacement ]]; then
      cp "$checkout.variant" "$checkout/$relative_path"
    fi
  else
    printf '\n# Disposable edit.\n' >>"$checkout/$relative_path"
    if [[ $state == staged ]]; then
      git -C "$checkout" add -- "$relative_path"
    fi
  fi

  # Stop just after the identity check, even when the original bytes pass.
  if [[ $name == run-synthetic-ci.sh ]]; then
    arguments=("$source_root" "$result_file" "$(uname -m)" "$python_executable")
    rm -- "$checkout/.github/workflows/fido-custody-qualification.yml"
    if [[ $state == original ]]; then
      expected_message='workflow file is unavailable in the implementation checkout'
    fi
  else
    arguments=("$source_root" "$python_executable")
    if [[ $state == original ]]; then
      expected_message="$checkout/missing/fido-qualification-tdd."
    fi
  fi

  if TEST_TMPDIR="$checkout/missing" TMPDIR="$checkout/missing" \
    bash "$checkout/$relative_path" "${arguments[@]}" >"$output_file" 2>&1; then
    printf 'expected %s (%s) to stop before running checks\n' "$name" "$state" >&2
    return 1
  fi
  grep -F "$expected_message" "$output_file" >/dev/null
  [[ ! -e $result_file ]]
}

assert_checkout_fixture_is_unused() {
  local checkout=$1 fixture=$2 result_file=$3
  local output_file="$checkout.log"
  local status=0
  (
    cd "$checkout"
    TMPDIR="$scratch_directory" bash "$runner" "$checkout" "$result_file" "$(uname -m)" "$python_executable"
  ) >"$output_file" 2>&1 || status=$?
  if grep -F 'FIDO_CHECKOUT_FIXTURE_READ' "$output_file" >/dev/null; then
    printf 'checker selected checkout fixture: %s\n' "$fixture" >&2
    cat "$output_file" >&2
    return 1
  fi
  if ((status != 0)); then
    cat "$output_file" >&2
    return "$status"
  fi
  assert_both_modes_passed "$result_file"
}

test_checkout_shadow_is_excluded() {
  local relative_path=$1
  local checkout="$scratch_directory/shadow-${relative_path//\//-}"
  local fixture="$checkout/$relative_path"

  git -c advice.detachedHead=false clone --quiet --no-local --depth 1 -- "$source_root" "$checkout"
  mkdir -p "${fixture%/*}"
  # Parsing this line reports its marker before Python can execute any fixture code.
  printf 'FIDO_CHECKOUT_FIXTURE_READ = )\n' >"$fixture"
  printf '/%s\n' "$relative_path" >>"$checkout/.git/info/exclude"
  git -C "$checkout" check-ignore -q -- "$relative_path"
  assert_checkout_fixture_is_unused "$checkout" "$fixture" "$checkout-result.json"
}

test_checkout_bytecode_is_excluded() {
  local variant=$1
  local checkout="$scratch_directory/bytecode-$variant"
  local result_file="$checkout-result.json"
  local cache_file ignored_path

  git -c advice.detachedHead=false clone --quiet --no-local --depth 1 -- "$source_root" "$checkout"
  printf '\n*.[pP][yY][cC]\n' >>"$checkout/.git/info/exclude"
  if [[ $variant == linked ]]; then
    ignored_path=adapters/__pycache__
    mkdir "$scratch_directory/adapter-cache"
    ln -s "$scratch_directory/adapter-cache" "$checkout/$ignored_path"
    printf '/%s\n' "$ignored_path" >>"$checkout/.git/info/exclude"
  fi
  cache_file=$("$python_executable" -I -S -B - "$checkout" "$variant" <<'PYTHON'
import importlib.util
import pathlib
import py_compile
import sys

module = pathlib.Path(sys.argv[1]) / "adapters/fido_custody.py"
optimize = int(sys.argv[2] == "optimized")
cache = pathlib.Path(importlib.util.cache_from_source(str(module), optimization=optimize or ""))
if sys.argv[2] == "mixed-case":
    cache = cache.with_suffix(".PyC")
print(py_compile.compile(str(module), cfile=str(cache), optimize=optimize, doraise=True))
PYTHON
)
  git -C "$checkout" check-ignore -q -- "${ignored_path:-$cache_file}"
  [[ -z $(git -C "$checkout" status --porcelain=v1 --untracked-files=all) ]]
  assert_checkout_fixture_is_unused "$checkout" "$cache_file" "$result_file"
}

test_unrelated_bytecode_is_accepted() {
  local location=$1
  local checkout="$scratch_directory/$location-source"
  local result_file="$scratch_directory/$location.json"
  local helper_directory

  git -c advice.detachedHead=false clone --quiet --no-local --depth 1 -- "$source_root" "$checkout"
  if [[ $location == target ]]; then
    helper_directory="$checkout/target/build-helper"
    mkdir -p "$helper_directory"
  else
    helper_directory="$scratch_directory/tool-environment"
    mkdir "$helper_directory"
    ln -s "$helper_directory" "$checkout/.env.tools"
  fi
  printf 'pass\n' >"$helper_directory/helper.py"
  "$python_executable" -I -S -B -m py_compile "$helper_directory/helper.py"
  [[ -z $(git -C "$checkout" status --porcelain=v1 --untracked-files=all) ]]

  TMPDIR="$scratch_directory" \
    bash "$runner" "$checkout" "$result_file" "$(uname -m)" "$python_executable"
  assert_both_modes_passed "$result_file"
}

test_checker_failure_propagation() {
  local output_file="$scratch_directory/checker-failure.log"
  local result_file="$scratch_directory/checker-failure.json"
  local temporary_root=$1 expected_error=$2 checkout=$3

  if TMPDIR="$temporary_root" \
    bash "$runner" "$checkout" "$result_file" "$(uname -m)" "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected direct checker failures to fail the qualification run\n' >&2
    return 1
  fi
  [[ $(grep -Fxc "RuntimeError: $expected_error" "$output_file") == 2 ]]
  "$python_executable" -I -S -B - "$result_file" <<'PY'
import json
import pathlib
import sys

result = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["outcome"] == "failed"
assert result["checks"] == {"normal_exit": 1, "optimized_exit": 1}
PY
}

test_imported_dependency_digest_rejection() {
  local controlled_source="$scratch_directory/controlled-source"
  local control_result="$scratch_directory/dependency-control.json"
  local mismatch_result="$scratch_directory/dependency-mismatch.json"
  local output_file="$scratch_directory/dependency-mismatch.log"
  local disposable_root="$scratch_directory/dependency-tmp"

  local original replacement
  mkdir "$disposable_root"
  git -c advice.detachedHead=false clone --quiet --no-local --depth 1 -- "$source_root" "$controlled_source"
  original=$(git -C "$controlled_source" rev-parse HEAD:adapters/fido-custody-v1.md)
  replacement=$(git -C "$controlled_source" hash-object -w --stdin </dev/null)
  git -C "$controlled_source" replace "$original" "$replacement"
  TMPDIR="$disposable_root" \
    bash "$runner" "$controlled_source" "$control_result" "$(uname -m)" "$python_executable"

  local dependency
  for dependency in \
    adapters/fido_custody.py \
    adapters/fido-custody-v1.md \
    conformance/check-fido-custody.py \
    conformance/test_support.py \
    sacrysty_runtime/__init__.py \
    sacrysty_runtime/process_groups.py \
    sacrysty_runtime/strict_json.py; do
    printf '\n' >>"$controlled_source/$dependency"
    if TMPDIR="$disposable_root" \
      bash "$runner" "$controlled_source" "$mismatch_result" "$(uname -m)" "$python_executable" \
      >"$output_file" 2>&1; then
      printf 'expected a changed imported dependency to be rejected\n' >&2
      return 1
    fi
    grep -F \
      "source digest mismatch for $dependency:" \
      "$output_file" >/dev/null
    if [[ -e $mismatch_result || -L $mismatch_result ]]; then
      printf 'dependency mismatch must be rejected before checker execution\n' >&2
      return 1
    fi
    cp "$source_root/$dependency" "$controlled_source/$dependency"
  done
}

test_result_links_do_not_mutate_source() {
  local controlled_source="$scratch_directory/linked-result-source"
  local result_directory="$scratch_directory/linked-result-output"
  local disposable_root="$scratch_directory/linked-result-tmp"
  local symlink_result="$result_directory/symlink-result.json"
  local symlink_target="$controlled_source/sacrysty_runtime/strict_json.py"
  local hardlink_result="$result_directory/hardlink-result.json"
  local hardlink_target="$controlled_source/conformance/test_support.py"

  mkdir "$controlled_source" "$result_directory" "$disposable_root"
  cp -R "$source_root/." "$controlled_source"

  ln -s "$symlink_target" "$symlink_result"
  TMPDIR="$disposable_root" \
    bash "$runner" "$controlled_source" "$symlink_result" "$(uname -m)" "$python_executable"
  if [[ -L $symlink_result ]]; then
    printf 'result writing followed an existing symlink\n' >&2
    return 1
  fi
  if ! cmp -s "$source_root/sacrysty_runtime/strict_json.py" "$symlink_target"; then
    printf 'result writing modified a symlinked source file\n' >&2
    return 1
  fi

  ln "$hardlink_target" "$hardlink_result"
  TMPDIR="$disposable_root" \
    bash "$runner" "$controlled_source" "$hardlink_result" "$(uname -m)" "$python_executable"
  if [[ $hardlink_result -ef $hardlink_target ]]; then
    printf 'result writing retained a hard link to a source file\n' >&2
    return 1
  fi
  if ! cmp -s "$source_root/conformance/test_support.py" "$hardlink_target"; then
    printf 'result writing modified a hard-linked source file\n' >&2
    return 1
  fi
  if [[ -n $(git -C "$controlled_source" status --porcelain=v1 --untracked-files=all) ]]; then
    printf 'linked result writing left the controlled source dirty\n' >&2
    return 1
  fi

  "$python_executable" -I -S -B - "$symlink_result" "$hardlink_result" <<'PY'
import json
import pathlib
import sys

for result_path in map(pathlib.Path, sys.argv[1:]):
    result = json.loads(result_path.read_text(encoding="utf-8"))
    assert result["outcome"] == "passed"
    assert result["source"]["clean_after"] is True
PY
}

test_successful_candidate_run_records_observations() {
  local result_file="$scratch_directory/success.json"
  local disposable_root="$scratch_directory/tmp"
  local workflow_file="$root_directory/.github/workflows/fido-custody-qualification.yml"

  mkdir "$disposable_root"
  TMPDIR="$disposable_root" \
    bash "$runner" "$source_root" "$result_file" "$(uname -m)" "$python_executable"
  "$python_executable" -I -S -B - "$result_file" "$workflow_file" "$source_root" "$python_executable" "$source_revision" <<'PY'
import hashlib
import json
import pathlib
import sys

result_path = pathlib.Path(sys.argv[1])
workflow_path = pathlib.Path(sys.argv[2])
source_root = pathlib.Path(sys.argv[3])
selected_python = pathlib.Path(sys.argv[4]).resolve(strict=True)
result = json.loads(result_path.read_text(encoding="utf-8"))
expected_workflow_digest = hashlib.sha256(workflow_path.read_bytes()).hexdigest()
expected_inputs = {
    "adapters/fido_custody.py",
    "adapters/fido-custody-v1.md",
    "conformance/check-fido-custody.py",
    "conformance/test_support.py",
    "sacrysty_runtime/__init__.py",
    "sacrysty_runtime/process_groups.py",
    "sacrysty_runtime/strict_json.py",
}
assert set(result["source"]["sha256"]) == expected_inputs
for relative_path in expected_inputs:
    expected_digest = hashlib.sha256((source_root / relative_path).read_bytes()).hexdigest()
    assert result["source"]["sha256"][relative_path] == expected_digest
assert result["source"]["revision"] == sys.argv[5]
assert result["outcome"] == "passed"
assert result["candidate_bound"] is True
assert result["provisional"] is True
assert result["checks"] == {"normal_exit": 0, "optimized_exit": 0}
assert result["source"]["clean_before"] is True
assert result["source"]["clean_after"] is True
assert result["workflow"]["file_sha256"] == expected_workflow_digest
preparation = result["preparation_receipts"]
assert preparation["file"] == "qualification/fido-custody/preparation-2026-09-16.md"
preparation_path = workflow_path.parents[2] / preparation["file"]
assert preparation["file_sha256"] == hashlib.sha256(preparation_path.read_bytes()).hexdigest()
assert preparation["historical_manifest_bytes"] == "unavailable"
assert "public_inputs_manifest_sha256" not in preparation
assert "primary_sources_manifest_sha256" not in preparation
assert result["runner"]["observed_architecture"] == result["runner"]["expected_architecture"]
assert result["python"]["implementation"]
assert result["python"]["version"]
assert pathlib.Path(result["python"]["executable"]) == selected_python
assert result["python"]["executable_sha256"] == hashlib.sha256(selected_python.read_bytes()).hexdigest()
assert pathlib.Path(sys.executable).resolve(strict=True) == selected_python
PY
}

main() {
  if (($# != 2)); then
    printf 'usage: %s FROZEN_SOURCE_ROOT PYTHON_EXECUTABLE\n' "$0" >&2
    return 2
  fi
  if [[ -z ${TEST_TMPDIR:-} ]]; then
    printf 'TEST_TMPDIR must name writable disposable storage\n' >&2
    return 2
  fi

  local prerequisite script_path script_directory
  for prerequisite in bash chmod cmp cp git grep ln mkdir mktemp realpath rm uname; do
    if ! command -v "$prerequisite" >/dev/null; then
      printf 'required command is unavailable: %s\n' "$prerequisite" >&2
      return 2
    fi
  done

  script_path=$(realpath -- "${BASH_SOURCE[0]}")
  script_directory=${script_path%/*}
  root_directory=$(realpath -- "$script_directory/../..")
  local harness_path=qualification/fido-custody/test-run-synthetic-ci.sh
  if ! git --no-replace-objects -C "$root_directory" cat-file blob "${SACRYSTY_WORKFLOW_SHA:-HEAD}:$harness_path" |
    cmp -s - "$script_path"; then
    printf 'implementation blob mismatch: %s\n' "$harness_path" >&2
    return 1
  fi
  runner="$root_directory/qualification/fido-custody/run-synthetic-ci.sh"
  source_root=$(realpath -- "$1")
  python_executable=$2
  source_revision=$(git -C "$source_root" rev-parse --verify "HEAD^{commit}")
  implementation_revision=$(git -C "$root_directory" rev-parse --verify "HEAD^{commit}")
  scratch_directory=$(mktemp -d "$TEST_TMPDIR/fido-qualification-tdd.XXXXXX")
  scratch_directory=$(realpath -- "$scratch_directory")
  trap 'rm -rf -- "$scratch_directory"' EXIT

  local script state variant
  for script in run-synthetic-ci.sh test-run-synthetic-ci.sh; do
    for state in unstaged staged replacement original; do
      test_implementation_blob_check "$script" "$state"
    done
  done
  test_forwarding_python_wrapper_is_rejected_without_execution
  for variant in normal optimized mixed-case linked; do
    test_checkout_bytecode_is_excluded "$variant"
  done
  test_checkout_shadow_is_excluded adapters/fido_custody/__init__.py
  test_checkout_shadow_is_excluded fractions.py
  # The launcher binds this namespace itself. The cancellation callers import it afresh.
  test_checkout_shadow_is_excluded adapters/__init__.py
  test_unrelated_bytecode_is_accepted target
  test_unrelated_bytecode_is_accepted linked-environment
  test_ambient_python_packages_are_excluded
  test_failed_preflight_invalidates_reused_results
  test_source_contained_storage
  test_result_links_do_not_mutate_source
  test_source_identity_rejection
  test_checker_failure_propagation "$scratch_directory/missing" "TMPDIR is unavailable" "$source_root"
  test_imported_dependency_digest_rejection
  test_successful_candidate_run_records_observations
  printf 'fido custody qualification runner tests passed\n'
}

main "$@"
