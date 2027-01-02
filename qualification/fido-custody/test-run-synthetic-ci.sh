#!/usr/bin/env bash
set -euo pipefail

readonly storage_refusal='result storage must be outside the checkout that encloses the synthetic source'
readonly line_break_refusal='result directory path must not contain a line break'

clone_checkout() {
  git -c advice.detachedHead=false clone --quiet --no-local --depth 1 -- "$1" "$2"
}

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

  "$python_executable" -I -S -B - "$result_file" <<'PY'
import json
import pathlib
import sys

result = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["outcome"] == "passed"
assert result["checks"] == {"normal_exit": 0, "optimized_exit": 0}
PY
}

# Run a checker from a directory that holds a competing pathlib. That module
# records the command of each process that loads it, then hands over to the
# genuine one, so a child that loads it still finishes its work.
run_checker_beside_competing_module() {
  local checkout=$1 directory=$2
  mkdir "$directory" "$directory.tmp"
  cat >"$directory/pathlib.py" <<'PY'
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, f"loaded-{os.getpid()}"), "w") as record:
    record.write("\n".join(sys.orig_argv))
sys.path[:] = [entry for entry in sys.path if os.path.abspath(entry) != here]
del sys.modules["pathlib"]
import pathlib
PY
  (cd "$directory" && TMPDIR="$directory.tmp" \
    "$python_executable" -I -S -B "$checkout/conformance/check-fido-custody.py")
}

test_marker_children_ignore_caller_directory() {
  local pinned="$scratch_directory/competing-module-pinned"
  local control="$scratch_directory/competing-module-control"
  local control_source="$scratch_directory/competing-module-control-source"

  run_checker_beside_competing_module "$source_root" "$pinned"

  # Without a control, an empty record could mean that no child ran. Remove the
  # isolation flags from the four launches; every child must then be recorded.
  mkdir "$control_source"
  cp -R "$source_root/." "$control_source"
  "$python_executable" -I -S -B - "$pinned" "$control_source/conformance/check-fido-custody.py" <<'PY'
import pathlib
import sys

loaded = [path.read_text() for path in pathlib.Path(sys.argv[1]).glob("loaded-*")]
if loaded:
    sys.exit("a checker child imported from the caller's working directory:\n" + "\n\n".join(loaded))
checker = pathlib.Path(sys.argv[2])
script = checker.read_text(encoding="utf-8")
isolated = '[sys.executable, "-I", "-S", "-B", "-c", '
if script.count(isolated) != 4:
    sys.exit("could not remove isolation from the four marker-producing children")
checker.write_text(script.replace(isolated, '[sys.executable, "-c", '), encoding="utf-8")
PY
  run_checker_beside_competing_module "$control_source" "$control"
  "$python_executable" -I -S -B - "$control" <<'PY'
import pathlib
import sys

loaded = [path.read_text() for path in pathlib.Path(sys.argv[1]).glob("loaded-*")]
for marker in (
    "interrupt-child-pid",
    "ordered-descendant-ready",
    "redirected-child-ready",
    "cleanup-denied-child-pid",
    "readiness-producer-pid",
):
    if not any(marker in command for command in loaded):
        sys.exit(f"control did not observe the child that writes {marker}")
PY
}

test_failed_preflight_invalidates_reused_results() {
  local output_file="$scratch_directory/reused-result-preflight.log"
  local symlink_result="$scratch_directory/reused-symlink.json"
  local symlink_target="$scratch_directory/reused-symlink-target"
  local symlink_expected="$scratch_directory/reused-symlink-expected"
  local hardlink_result="$scratch_directory/reused-hardlink.json"
  local hardlink_target="$scratch_directory/reused-hardlink-target"
  local hardlink_expected="$scratch_directory/reused-hardlink-expected"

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

test_source_contained_result_request_preserves_source() {
  local controlled_source="$scratch_directory/contained-result-source"
  local existing_result="$controlled_source/existing-result.json"
  local expected_result="$scratch_directory/contained-result-expected"
  local missing_result="$controlled_source/missing/result.json"
  local output_file="$scratch_directory/contained-result.log"
  local status_before status_after

  mkdir "$controlled_source"
  cp -R "$source_root/." "$controlled_source"
  printf '{"outcome":"passed","stale":true}\n' >"$existing_result"
  printf '{"outcome":"passed","stale":true}\n' >"$expected_result"
  status_before=$(git -C "$controlled_source" status --porcelain=v1 --untracked-files=all)

  if bash "$runner" "$controlled_source" "$existing_result" "$(uname -m)" "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected source-contained result storage to be rejected\n' >&2
    return 1
  fi
  grep -F "$storage_refusal" "$output_file" >/dev/null
  if ! cmp -s "$expected_result" "$existing_result"; then
    printf 'invalid result request deleted or changed a source-contained file\n' >&2
    return 1
  fi

  if bash "$runner" "$controlled_source" "$missing_result" "$(uname -m)" "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected missing source-contained result storage to be rejected\n' >&2
    return 1
  fi
  grep -F "$storage_refusal" "$output_file" >/dev/null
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
  local reason="source revision mismatch: expected $source_revision, observed $implementation_revision"
  assert_source_refusal "$runner" "$root_directory" "$reason"
  assert_harness_source_refusal "$root_directory" "$reason"
}

test_implementation_blob_check() {
  local name=$1 state=$2
  local checkout="$scratch_directory/$name-$state"
  local relative_path="qualification/fido-custody/$name"
  local script="$checkout/$relative_path"
  local result_file="$checkout-result.json"
  local output_file="$checkout.log"
  local expected_message="implementation blob mismatch: $relative_path"
  local original replacement
  local -a arguments

  clone_checkout "$root_directory" "$checkout"
  if [[ $state == replacement || $state == original ]]; then
    original=$(git -C "$checkout" rev-parse "HEAD:$relative_path")
    { cat "$checkout/$relative_path"; printf '\n'; } >"$checkout.variant"
    replacement=$(git -C "$checkout" hash-object -w -- "$checkout.variant")
    git -C "$checkout" replace "$original" "$replacement"
    if [[ $state == replacement ]]; then
      cp "$checkout.variant" "$checkout/$relative_path"
    fi
  else
    if [[ $state == sibling ]]; then
      # Run an edited copy while the file at the expected path stays unchanged.
      script="$checkout/qualification/fido-custody/sibling.sh"
      cp "$checkout/$relative_path" "$script"
    fi
    printf '\n# Disposable edit.\n' >>"$script"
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
    bash "$script" "${arguments[@]}" >"$output_file" 2>&1; then
    printf 'expected %s (%s) to stop before running checks\n' "$name" "$state" >&2
    return 1
  fi
  if ! grep -F "$expected_message" "$output_file" >/dev/null; then
    cat "$output_file" >&2
    return 1
  fi
  [[ ! -e $result_file ]]
}

assert_source_refusal() {
  local selected_runner=$1 checkout=$2 reason=$3 result_state=${4:-cleared}
  local result=${5:-$scratch_directory/refusal.json} output="$scratch_directory/refusal.log"
  printf '{"outcome":"passed","stale":true}\n' >"$result"
  if TMPDIR="$scratch_directory" bash "$selected_runner" "$checkout" "$result" "$(uname -m)" "$python_executable" \
    >"$output" 2>&1; then
    printf 'runner accepted source despite %s\n' "$reason" >&2
    return 1
  fi
  if [[ $reason == "$storage_refusal" || $reason == "$line_break_refusal" ||
    $reason == 'runner path '* || $reason == 'Python executable path '* ]]; then
    printf '%s\n' "$reason" | cmp - "$output"
  else
    printf '%s. Use a fresh checkout of the pinned revision.\n' "$reason" | cmp - "$output"
  fi
  if [[ $result_state == preserved ]]; then
    printf '{"outcome":"passed","stale":true}\n' | cmp - "$result"
  else
    [[ ! -e $result && ! -L $result ]]
  fi
}

assert_harness_source_refusal() {
  local checkout=$1 reason=$2
  local output="$scratch_directory/harness-refusal.log"
  if TEST_TMPDIR="${3:-$scratch_directory}" bash "$root_directory/qualification/fido-custody/test-run-synthetic-ci.sh" \
    "$checkout" "$python_executable" >"$output" 2>&1; then
    printf 'harness accepted source despite %s\n' "$reason" >&2
    return 1
  fi
  printf '%s. Use a fresh checkout of the pinned revision.\n' "$reason" | cmp - "$output"
}

test_nested_source_is_rejected() {
  local checkout="$source_root/docs" reason='source directory must be the Git worktree root'
  assert_source_refusal "$runner" "$checkout" "$reason"
  # The harness must reject this itself, before creating scratch storage for its runner fixtures.
  assert_harness_source_refusal "$checkout" "$reason" "$scratch_directory/missing"
}

# Request a result inside or through the checkout that encloses a nested source.
# The refusal must leave that checkout as it was.
assert_enclosing_checkout_is_preserved() {
  local checkout=$1 result=$2
  local reason=${3:-$storage_refusal} nested=${4:-docs}
  local output="$scratch_directory/enclosing-checkout.log"
  printf 'preserve\n' >"$checkout/sibling-result"
  if bash "$runner" "$checkout/$nested" "$result" "$(uname -m)" "$python_executable" >"$output" 2>&1; then
    printf 'expected nested source to be rejected\n' >&2
    return 1
  fi
  printf 'preserve\n' | cmp - "$checkout/sibling-result"
  if [[ -e $checkout/missing ]]; then
    printf 'refused result request created a directory in the source checkout\n' >&2
    return 1
  fi
  if ! grep -F "$reason" "$output" >/dev/null; then
    cat "$output" >&2
    return 1
  fi
}

test_nested_source_result_preserves_enclosing_checkout() {
  local checkout="$scratch_directory/nested-result-source"
  local alternate="$scratch_directory/NESTED-RESULT-SOURCE"
  clone_checkout "$source_root" "$checkout"
  assert_enclosing_checkout_is_preserved "$checkout" "$checkout/sibling-result"
  assert_enclosing_checkout_is_preserved "$checkout" "$checkout/missing/result"
  # This result is outside the checkout, but its spelling passes through it.
  assert_enclosing_checkout_is_preserved "$checkout" "$checkout/missing/../../outside/result" \
    'source directory must be the Git worktree root'
  if [[ $alternate -ef $checkout ]]; then
    assert_enclosing_checkout_is_preserved "$checkout" "$alternate/sibling-result"
    assert_enclosing_checkout_is_preserved "$checkout" "$alternate/missing/result"
  fi
}

test_root_level_result_spares_current_directory() {
  # Nothing named after the scratch directory exists directly under /.
  local directory="$scratch_directory/root-level-result" name=${scratch_directory##*/}
  local output="$scratch_directory/root-level-result.log"
  mkdir "$directory"
  printf 'preserve\n' >"$directory/$name"
  if (cd "$directory" && bash "$runner" "$source_root/docs" "/$name" "$(uname -m)" "$python_executable") \
    >"$output" 2>&1; then
    printf 'expected nested source to be rejected\n' >&2
    return 1
  fi
  printf 'preserve\n' | cmp - "$directory/$name"
  grep -F 'source directory must be the Git worktree root' "$output" >/dev/null
}

test_undiscoverable_checkout_is_preserved() {
  local kind=$1 outer="$scratch_directory/undiscoverable-$1" shim="$scratch_directory/undiscoverable-bin"
  local checkout="$outer/checkout" root_reason='source directory must be the Git worktree root' PATH=$PATH REAL_GIT
  local reason=$root_reason
  git init --quiet "$outer"
  clone_checkout "$source_root" "$checkout"
  case $kind in
    unreported)
      # Git reports no root for a checkout that it does not trust, for example.
      mkdir "$shim"
      cat >"$shim/git" <<'SH'
#!/bin/sh
for arg do
  if [ "$arg" = --show-toplevel ]; then exit 128; fi
done
exec "$REAL_GIT" "$@"
SH
      chmod +x "$shim/git"
      REAL_GIT=$(type -P git)
      export REAL_GIT
      PATH="$shim:$PATH"
      ;;
    damaged)
      rm -- "$checkout/.git/HEAD"
      reason='cannot resolve source checkout HEAD'
      ;;
    redirected)
      mkdir "$checkout.other"
      git -C "$checkout" config core.worktree "$checkout.other"
      ;;
    redirected-to-source)
      # Git now accepts the nested source as a root. An empty index gives the
      # runner a predictable reason to refuse it.
      rm -- "$checkout/.git/index"
      git -C "$checkout" config core.worktree "$checkout/docs"
      reason='source checkout index differs from the pinned commit'
      ;;
  esac
  assert_enclosing_checkout_is_preserved "$checkout" "$checkout/sibling-result"
  assert_enclosing_checkout_is_preserved "$checkout" "$checkout/missing/result"
  # A result outside the checkout must still be invalidated, even in an outer
  # repository. Git places a damaged checkout in the repository that encloses it,
  # so a result in that repository is preserved instead.
  if [[ $kind == damaged ]]; then
    assert_source_refusal "$runner" "$checkout" "$storage_refusal" preserved "$outer/stale.json"
  else
    assert_source_refusal "$runner" "$checkout" "$root_reason" cleared "$outer/stale.json"
  fi
  assert_source_refusal "$runner" "$checkout/docs" "$reason"
  if [[ $kind == redirected ]]; then
    # The worktree that Git reports is protected, even outside the checkout.
    assert_source_refusal "$runner" "$checkout" "$storage_refusal" preserved "$checkout.other/stale.json"
    # A line break that ends the reported name makes it a different directory.
    mkdir "$checkout.other"$'\n'
    git -C "$checkout" config core.worktree "$checkout.other"$'\n'
    assert_source_refusal "$runner" "$checkout" "$root_reason" cleared "$checkout.other/stale.json"
    # The reported name can also differ from the source's only by that line break.
    mkdir "$checkout"$'\n'
    git -C "$checkout" config core.worktree "$checkout"$'\n'
    assert_source_refusal "$runner" "$checkout" "$root_reason" cleared "$outer/stale.json"
    assert_harness_source_refusal "$checkout" "$root_reason" "$scratch_directory/missing"
    # The harness must read the directory it was given, not the one without it.
    assert_harness_source_refusal "$checkout"$'\n' 'cannot resolve source checkout HEAD' "$scratch_directory/missing"
  fi
}

test_line_break_in_result_directory_is_rejected() {
  local base="$scratch_directory/line-break" checkout="$scratch_directory/line-break/checkout"
  mkdir "$base" "$base/first"$'\n' "$base/second"$'\n'
  clone_checkout "$source_root" "$checkout"
  # Without its final line break, each directory's name is a link: the first to
  # the second directory, and the second into the source checkout.
  ln -s $'second\n' "$base/first"
  ln -s checkout/docs "$base/second"
  printf 'preserve\n' >"$checkout/docs/r.json"
  assert_source_refusal "$runner" "$checkout" "$line_break_refusal" preserved "$base/first"$'\n/r.json'
  printf 'preserve\n' | cmp - "$checkout/docs/r.json"

  assert_enclosing_checkout_is_preserved "$checkout" "$base/line"$'\nbreak/result' "$line_break_refusal"
  if [[ -e "$base/line"$'\nbreak' ]]; then
    printf 'refused result request created a directory with a line break in its name\n' >&2
    return 1
  fi
}

test_stray_git_entry_does_not_end_boundary() {
  local kind=$1 checkout="$scratch_directory/stray-$1" nested=docs result
  clone_checkout "$source_root" "$checkout"
  case $kind in
    directory) mkdir "$checkout/docs/.git" ;;
    file) printf 'not a repository\n' >"$checkout/docs/.git" ;;
    file-between)
      printf 'not a repository\n' >"$checkout/docs/.git"
      nested=docs/adr
      ;;
  esac
  for result in "$checkout/sibling-result" "$checkout/missing/result"; do
    assert_enclosing_checkout_is_preserved "$checkout" "$result" "$storage_refusal" "$nested"
  done
}

test_uncommitted_evidence_is_rejected() {
  local path=$1 checkout="$scratch_directory/implementation-evidence" output="$scratch_directory/implementation-evidence.log"
  clone_checkout "$root_directory" "$checkout"
  printf '\n# Uncommitted evidence edit.\n' >>"$checkout/$path"
  if TMPDIR="$scratch_directory" bash "$checkout/qualification/fido-custody/run-synthetic-ci.sh" \
    "$source_root" "$scratch_directory/implementation-evidence.json" "$(uname -m)" "$python_executable" >"$output" 2>&1; then
    printf 'expected uncommitted evidence to be rejected: %s\n' "$path" >&2
    return 1
  fi
  grep -F "implementation blob mismatch: $path" "$output" >/dev/null
  if [[ -e $scratch_directory/implementation-evidence.json ]]; then
    printf 'refused evidence left a result: %s\n' "$path" >&2
    return 1
  fi
  rm -rf -- "$checkout"
}

test_line_break_in_executed_path_is_rejected() {
  local base="$scratch_directory/executed-line-break" directory=qualification/fido-custody
  local checkout="$base/checkout" output="$base/harness.log" reason='runner path must not contain a line break'
  mkdir "$base"
  # Put a usable neighbor at each name without its final line break.
  clone_checkout "$root_directory" "$checkout"
  clone_checkout "$root_directory" "$checkout"$'\n'
  assert_source_refusal "$checkout"$'\n'"/$directory/run-synthetic-ci.sh" "$source_root" "$reason" preserved
  cp "$runner" "$checkout/$directory/run-synthetic-ci.sh"$'\n'
  assert_source_refusal "$checkout/$directory/run-synthetic-ci.sh"$'\n' "$source_root" "$reason" preserved
  ln -s "$python_executable" "$base/python"
  : >"$base/python"$'\n'
  python_executable="$base/python"$'\n' assert_source_refusal "$runner" "$source_root" \
    'Python executable path must not contain a line break' preserved

  if TEST_TMPDIR="$base/missing" bash "$checkout"$'\n'"/$directory/test-run-synthetic-ci.sh" \
    "$source_root" "$python_executable" >"$output" 2>&1; then
    printf 'expected the harness to refuse a line break in its own path\n' >&2
    return 1
  fi
  printf 'harness path must not contain a line break\n' | cmp - "$output"
}

test_ambient_git_worktree_cannot_move_boundary() {
  local checkout="$scratch_directory/ambient-worktree-source" other="$scratch_directory/ambient-worktree-other"
  local result
  clone_checkout "$source_root" "$checkout"
  clone_checkout "$source_root" "$other"
  for result in "$checkout/sibling-result" "$checkout/missing/result"; do
    GIT_DIR="$other/.git" GIT_WORK_TREE="$other" \
      assert_enclosing_checkout_is_preserved "$checkout" "$result"
    GIT_DIR="$checkout/.git" GIT_WORK_TREE="$checkout/docs" \
      assert_enclosing_checkout_is_preserved "$checkout" "$result"
  done
}

test_alternate_index_cannot_hide_staged_change() {
  local checkout="$scratch_directory/alternate-index-source" clean_index="$scratch_directory/clean-index"
  local result="$scratch_directory/alternate-index-result" output="$scratch_directory/alternate-index.log" blob
  clone_checkout "$source_root" "$checkout"
  cp "$checkout/.git/index" "$clean_index"
  blob=$(printf 'Disposable staged edit.\n' | git -C "$checkout" hash-object -w --stdin)
  git -C "$checkout" update-index --cacheinfo "100644,$blob,README.md"
  if GIT_INDEX_FILE="$clean_index" bash "$runner" "$checkout" "$result" "$(uname -m)" "$python_executable" >"$output" 2>&1; then
    printf 'runner accepted a staged change hidden by an alternate index\n' >&2
    return 1
  fi
  grep -F 'source checkout index differs from the pinned commit' "$output" >/dev/null
  [[ ! -e $result ]]
}

test_ambient_storage_cannot_hide_other_source() {
  local clean="$scratch_directory/ambient-storage-clean" moved="$scratch_directory/ambient-storage-moved"
  local empty="$scratch_directory/ambient-storage-empty" variable checkout location reason output result
  clone_checkout "$source_root" "$clean"
  clone_checkout "$source_root" "$moved"
  git -C "$moved" -c user.name=Disposable -c user.email=disposable@example.invalid -c commit.gpgSign=false \
    -c core.hooksPath=/dev/null commit --quiet --allow-empty --message 'Disposable other commit.'
  clone_checkout "$source_root" "$empty"
  rm -rf -- "${empty:?}/.git/objects/pack"
  # Git versions that don't know a variable ignore it, and the refusal is the same.
  for variable in GIT_REF_STORAGE_FORMAT GIT_REFERENCE_BACKEND GIT_OBJECT_STORAGE_FORMAT; do
    checkout=$moved location="$clean/.git" reason='source revision mismatch'
    if [[ $variable == GIT_OBJECT_STORAGE_FORMAT ]]; then
      checkout=$empty location="$clean/.git/objects" reason='cannot resolve source checkout HEAD'
    fi
    result="$scratch_directory/$variable-result" output="$scratch_directory/$variable.log"
    if env "$variable=files://$location" bash "$runner" "$checkout" "$result" "$(uname -m)" "$python_executable" >"$output" 2>&1; then
      printf 'runner accepted another source hidden by %s\n' "$variable" >&2
      return 1
    fi
    grep -F "$reason" "$output" >/dev/null
    [[ ! -e $result ]] || return 1
  done
}

test_source_lookup_failures() {
  local kind=$1 checkout="$scratch_directory/lookup-$1" reason runner_reason state=preserved
  case $kind in
    missing) reason='source root must name an existing directory' ;;
    file)
      : >"$checkout"
      reason='source root must name an existing directory'
      ;;
    inaccessible)
      mkdir "$checkout"
      chmod 000 "$checkout"
      reason='cannot resolve source directory'
      ;;
    line-break)
      # Only the runner refuses this, so skip the harness check below.
      mkdir "$checkout"$'\n'
      assert_source_refusal "$runner" "$checkout"$'\n' 'source directory path must not contain a line break' preserved
      return
      ;;
    nonrepo)
      mkdir "$checkout"
      reason='cannot resolve source checkout HEAD'
      state=cleared
      ;;
  esac
  runner_reason=$reason
  if [[ $kind == nonrepo && -n $scratch_is_enclosed ]]; then
    # The runner ignores this ceiling when it decides where a result may go.
    runner_reason=$storage_refusal
    state=preserved
  fi
  # Prevent Git from discovering a parent repository when TEST_TMPDIR is inside one.
  GIT_CEILING_DIRECTORIES="$scratch_directory" assert_source_refusal "$runner" "$checkout" "$runner_reason" "$state"
  if [[ $kind == nonrepo ]]; then
    # The source itself is protected, even without a repository.
    GIT_CEILING_DIRECTORIES="$scratch_directory" assert_source_refusal "$runner" "$checkout" \
      "$storage_refusal" preserved "$checkout/stale.json"
  fi
  GIT_CEILING_DIRECTORIES="$scratch_directory" assert_harness_source_refusal "$checkout" "$reason"
}

test_git_comparison_failure() {
  local kind=$1 checkout="$scratch_directory/git-$1" reason REAL_GIT
  clone_checkout "$source_root" "$checkout"
  case $kind in
    index)
      # Git cannot compare a corrupt index. A valid index with staged edits returns 1.
      printf 'invalid index' >"$checkout/.git/index"
      reason='cannot compare source checkout index with the pinned commit'
      ;;
    tree)
      # Let the real Git perform the index check, then fail only tree enumeration.
      local shim="$scratch_directory/failing-ls-tree"
      mkdir "$shim"
      cat >"$shim/git" <<'SH'
#!/bin/sh
for arg do
  if [ "$arg" = ls-tree ]; then exit 128; fi
done
exec "$REAL_GIT" "$@"
SH
      chmod +x "$shim/git"
      REAL_GIT=$(command -v git)
      export REAL_GIT
      local PATH="$shim:$PATH"
      reason='cannot read pinned source tree'
      ;;
  esac
  assert_source_refusal "$runner" "$checkout" "$reason"
}

test_source_checkout_change_is_rejected() {
  local kind=$1 entry reason
  local checkout="$scratch_directory/$kind-source"

  mkdir -p "$scratch_directory/empty-git-template"
  GIT_TEMPLATE_DIR="$scratch_directory/empty-git-template" \
    clone_checkout "$source_root" "$checkout"
  git -C "$checkout" config status.showUntrackedFiles no
  case $kind in
    untracked)
      entry=extra.txt
      : >"$checkout/$entry"
      reason="unexpected source checkout entry: $entry"
      ;;
    bytecode)
      entry=adapters/__pycache__
      mkdir -p "$checkout/.git/info"
      printf '/%s/\n' "$entry" >>"$checkout/.git/info/exclude"
      "$python_executable" -I -S -B -m py_compile "$checkout/adapters/fido_custody.py"
      git -C "$checkout" check-ignore -q -- "$entry/"
      reason="unexpected source checkout entry: $entry"
      assert_harness_source_refusal "$checkout" "$reason"
      ;;
    shadow)
      entry=adapters/fido_custody
      mkdir "$checkout/$entry"
      : >"$checkout/$entry/__init__.py"
      printf '/%s/\n' "$entry" >"$scratch_directory/excludes"
      git -C "$checkout" config core.excludesFile "$scratch_directory/excludes"
      git -C "$checkout" check-ignore -q -- "$entry/"
      reason="unexpected source checkout entry: $entry"
      ;;
    empty-ignored-directory)
      entry=adapters/empty-ignored
      mkdir "$checkout/$entry"
      mkdir -p "$checkout/.git/info"
      printf '/%s/\n' "$entry" >>"$checkout/.git/info/exclude"
      git -C "$checkout" check-ignore -q -- "$entry/"
      reason="unexpected source checkout entry: $entry"
      ;;
    assume-unchanged | skip-worktree)
      git -C "$checkout" update-index "--$kind" -- README.md
      printf '\n' >>"$checkout/README.md"
      git -C "$checkout" diff-files --quiet -- README.md
      reason='source digest mismatch for README.md: differs from pinned Git blob'
      ;;
    staged)
      printf '\n' >>"$checkout/README.md"
      git -C "$checkout" add -- README.md
      git -C "$checkout" restore --source=HEAD --worktree -- README.md
      cmp -s "$source_root/README.md" "$checkout/README.md"
      reason='source checkout index differs from the pinned commit'
      ;;
    mode)
      chmod +x "$checkout/README.md"
      reason='source checkout mode mismatch: README.md'
      ;;
    symlink)
      entry=conformance/check-fido-custody.py
      cp -p "$checkout/$entry" "$scratch_directory/symlink-target"
      rm -- "$checkout/$entry"
      ln -s "$scratch_directory/symlink-target" "$checkout/$entry"
      reason="source checkout mode mismatch: $entry"
      ;;
    unreadable)
      chmod 000 "$checkout/README.md"
      if [[ -r $checkout/README.md ]]; then
        printf 'unreadable file fixture requires a user who cannot read a mode-000 file\n' >&2
        return 1
      fi
      reason='cannot read source checkout entry: README.md'
      ;;
    digest-read-error)
      entry=adapters/fido-custody-v1.md
      local injection="$scratch_directory/digest-read-fault.sh"
      # Make the digest input unreadable only after the pinned-tree check.
      cat >"$injection" <<'SH'
unset BASH_ENV
set -T
trap '
  if [[ ${FUNCNAME[0]:-} == verify_source_checkout ]]; then
    trap - RETURN
    chmod 000 "$SACRYSTY_TEST_DIGEST_INPUT"
  fi
' RETURN
SH
      BASH_ENV="$injection" SACRYSTY_TEST_DIGEST_INPUT="$checkout/$entry" \
        assert_source_refusal "$runner" "$checkout" "cannot read source checkout entry: $entry"
      [[ ! -r $checkout/$entry ]]
      return
      ;;
    missing)
      rm -- "$checkout/README.md"
      reason='missing source checkout entry: README.md'
      ;;
  esac

  assert_source_refusal "$runner" "$checkout" "$reason"
}

test_checker_failure_propagation() {
  local output_file="$scratch_directory/checker-failure.log"
  local result_file="$scratch_directory/checker-failure.json"
  local temporary_root=$1 expected_error=$2

  printf '{"outcome":"passed","stale":true}\n' >"$result_file"
  if TMPDIR="$temporary_root" \
    bash "$runner" "$source_root" "$result_file" "$(uname -m)" "$python_executable" \
    >"$output_file" 2>&1; then
    printf 'expected direct checker failures to fail the qualification run\n' >&2
    return 1
  fi
  "$python_executable" -I -S -B - "$result_file" <<'PY'
import json
import pathlib
import sys

result = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["outcome"] == "failed"
assert result["checks"] == {"normal_exit": 1, "optimized_exit": 1}
PY
  [[ $(grep -Fxc "RuntimeError: $expected_error" "$output_file") == 2 ]]
}

test_expected_sha256_mismatch_is_rejected() {
  local input=$1
  local checkout="$scratch_directory/wrong-expected-digest-${input//\//_}"
  local runner_path=qualification/fido-custody/run-synthetic-ci.sh
  local expected observed fixture_revision

  clone_checkout "$root_directory" "$checkout"
  printf -v expected '%064d' 0
  observed=$("$python_executable" -I -S -B - "$checkout/$runner_path" "$source_root/$input" "$expected" <<'PY'
import hashlib
import pathlib
import sys

runner = pathlib.Path(sys.argv[1])
observed = hashlib.sha256(pathlib.Path(sys.argv[2]).read_bytes()).hexdigest()
expected = sys.argv[3]
script = runner.read_text(encoding="utf-8")
if script.count(observed) != 1 or observed == expected:
    sys.exit("could not substitute one incorrect expected SHA-256 in the fixture")
runner.write_text(script.replace(observed, expected), encoding="utf-8")
print(observed)
PY
)
  git -C "$checkout" -c user.name=Fixture -c user.email=fixture@example.invalid \
    -c commit.gpgSign=false -c core.hooksPath=/dev/null commit --quiet -m 'test: substitute an incorrect expected digest' -- "$runner_path"
  fixture_revision=$(git -C "$checkout" rev-parse HEAD)
  SACRYSTY_WORKFLOW_SHA="$fixture_revision" assert_source_refusal "$checkout/$runner_path" "$source_root" \
    "source digest mismatch for $input: expected $expected, observed $observed"
}

test_tracked_source_edits_are_rejected() {
  local controlled_source="$scratch_directory/controlled-source"
  local control_result="$scratch_directory/dependency-control.json"
  local disposable_root="$scratch_directory/dependency-tmp"

  local empty_tree replacement
  mkdir "$disposable_root"
  clone_checkout "$source_root" "$controlled_source"
  empty_tree=$(git -C "$controlled_source" mktree </dev/null)
  replacement=$(git -C "$controlled_source" -c user.name=Fixture -c user.email=fixture@example.invalid \
    -c commit.gpgSign=false commit-tree "$empty_tree" -m 'test: substitute an empty source tree')
  git -C "$controlled_source" replace "$source_revision" "$replacement"
  TMPDIR="$disposable_root" \
    bash "$runner" "$controlled_source" "$control_result" "$(uname -m)" "$python_executable"

  local dependency
  for dependency in "$@"; do
    printf '\n' >>"$controlled_source/$dependency"
    assert_source_refusal "$runner" "$controlled_source" \
      "source digest mismatch for $dependency: differs from pinned Git blob"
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

test_source_change_after_preflight_fails_run() {
  local kind=$1
  local checkout="$scratch_directory/$kind-after-preflight-source"
  local commands="$scratch_directory/$kind-after-preflight-bin"
  local result_file="$scratch_directory/$kind-after-preflight.json"
  local native_uname expected_arch runner_exit=0

  clone_checkout "$source_root" "$checkout"
  mkdir "$commands"
  if [[ $kind == ignored ]]; then
    mkdir -p "$checkout/.git/info"
    printf '/after-preflight.txt\n' >>"$checkout/.git/info/exclude"
    git -C "$checkout" check-ignore -q -- after-preflight.txt
  fi
  native_uname=$(type -P uname)
  expected_arch=$("$native_uname" -m)

  # The runner reads the architecture after verifying the source checkout.
  cat >"$commands/uname" <<'SH'
#!/bin/sh
set -eu
if [ "$#" -eq 1 ] && [ "$1" = -m ]; then
  case $SACRYSTY_POSTRUN_CHANGE in
    ignored)
      : >"$SACRYSTY_POSTRUN_SOURCE/after-preflight.txt"
      ;;
    index)
      blob=$(printf 'Disposable staged edit.\n' |
        git -C "$SACRYSTY_POSTRUN_SOURCE" hash-object -w --stdin)
      git -C "$SACRYSTY_POSTRUN_SOURCE" update-index --cacheinfo "100644,$blob,README.md"
      ;;
    head)
      old=$(git -C "$SACRYSTY_POSTRUN_SOURCE" rev-parse HEAD)
      tree=$(git -C "$SACRYSTY_POSTRUN_SOURCE" rev-parse 'HEAD^{tree}')
      commit=$(printf 'same tree, different revision\n' | git -C "$SACRYSTY_POSTRUN_SOURCE" -c user.name=Fixture -c user.email=fixture@example.invalid commit-tree "$tree")
      [ "$commit" != "$old" ]
      [ "$(git -C "$SACRYSTY_POSTRUN_SOURCE" rev-parse "$commit^{tree}")" = "$tree" ]
      git -C "$SACRYSTY_POSTRUN_SOURCE" update-ref HEAD "$commit"
      ;;
  esac
fi
exec "$SACRYSTY_POSTRUN_UNAME" "$@"
SH
  chmod +x "$commands/uname"

  PATH="$commands:$PATH" TMPDIR="$scratch_directory" \
    SACRYSTY_POSTRUN_SOURCE="$checkout" SACRYSTY_POSTRUN_UNAME="$native_uname" \
    SACRYSTY_POSTRUN_CHANGE="$kind" \
    bash "$runner" "$checkout" "$result_file" "$expected_arch" "$python_executable" || runner_exit=$?

  "$python_executable" -I -S -B - "$result_file" "$runner_exit" <<'PY'
import json
import pathlib
import sys

result = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
assert result["checks"] == {"normal_exit": 0, "optimized_exit": 0}, result["checks"]
assert result["source"]["clean_before"] is True, result["source"]
assert result["source"]["clean_after"] is False, result["source"]
assert result["outcome"] == "failed", result["outcome"]
assert int(sys.argv[2]) != 0, "runner accepted a source checkout changed after preflight"
PY
}

test_successful_candidate_run_records_observations() {
  local result_file="$scratch_directory/success.json"
  local disposable_root="$scratch_directory/tmp"
  local workflow_file="$root_directory/.github/workflows/fido-custody-qualification.yml"

  mkdir "$disposable_root"
  TMPDIR="$disposable_root" \
    bash "$runner" "$source_root" "$result_file" "$(uname -m)" "$python_executable"
  "$python_executable" -I -S -B - "$result_file" "$workflow_file" "$source_root" "$python_executable" "$source_revision" "${source_inputs[@]}" <<'PY'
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
expected_inputs = set(sys.argv[6:])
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
  for prerequisite in bash chmod cmp cp env git grep ln mkdir mktemp realpath rm uname; do
    if ! command -v "$prerequisite" >/dev/null; then
      printf 'required command is unavailable: %s\n' "$prerequisite" >&2
      return 2
    fi
  done

  [[ $(realpath -- "${BASH_SOURCE[0]}"; printf .) != *$'\n'*$'\n.' ]] ||
    { printf 'harness path must not contain a line break\n' >&2; return 1; }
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
  local source_error=
  if [[ ! -d $1 ]]; then
    source_error='source root must name an existing directory'
  elif ! source_root=$(CDPATH='' cd -- "$1" 2>/dev/null && pwd -P 2>/dev/null && printf .); then
    source_error='cannot resolve source directory'
  elif source_root=${source_root%$'\n.'}; ! source_revision=$(git --no-replace-objects -C "$source_root" rev-parse --verify 'HEAD^{commit}' 2>/dev/null); then
    source_error='cannot resolve source checkout HEAD'
  elif [[ $(git -C "$source_root" rev-parse --show-toplevel 2>/dev/null; printf .) != "$source_root"$'\n.' ]]; then
    source_error='source directory must be the Git worktree root'
  fi
  if [[ -n $source_error ]]; then
    printf '%s. Use a fresh checkout of the pinned revision.\n' "$source_error" >&2
    return 1
  fi
  python_executable=$2
  implementation_revision=$(git -C "$root_directory" rev-parse --verify "HEAD^{commit}")
  scratch_directory=$(mktemp -d "$TEST_TMPDIR/fido-qualification-tdd.XXXXXX")
  scratch_directory=$(realpath -- "$scratch_directory")
  trap '
    if [[ -d "$scratch_directory/lookup-inaccessible" ]]; then
      chmod u+rwx "$scratch_directory/lookup-inaccessible"
    fi
    rm -rf -- "$scratch_directory"
  ' EXIT

  # A fixture without a repository of its own cannot store a result beside itself
  # when another checkout encloses it.
  local scratch_is_enclosed='' ancestor=$scratch_directory
  while [[ -n $ancestor ]]; do
    ancestor=${ancestor%/*}
    if [[ -e $ancestor/.git || -L $ancestor/.git ]]; then
      scratch_is_enclosed=1
    fi
  done

  local script state
  for script in run-synthetic-ci.sh test-run-synthetic-ci.sh; do
    for state in unstaged staged sibling replacement original; do
      test_implementation_blob_check "$script" "$state"
    done
  done
  test_forwarding_python_wrapper_is_rejected_without_execution
  local kind
  for kind in missing file inaccessible line-break nonrepo; do
    test_source_lookup_failures "$kind"
  done
  test_nested_source_is_rejected
  test_nested_source_result_preserves_enclosing_checkout
  test_root_level_result_spares_current_directory
  for kind in unreported damaged redirected redirected-to-source; do
    test_undiscoverable_checkout_is_preserved "$kind"
  done
  for kind in directory file file-between; do
    test_stray_git_entry_does_not_end_boundary "$kind"
  done
  test_line_break_in_result_directory_is_rejected
  test_line_break_in_executed_path_is_rejected
  test_ambient_git_worktree_cannot_move_boundary
  test_alternate_index_cannot_hide_staged_change
  test_ambient_storage_cannot_hide_other_source
  test_uncommitted_evidence_is_rejected .github/workflows/fido-custody-qualification.yml
  test_uncommitted_evidence_is_rejected qualification/fido-custody/preparation-2026-09-16.md
  for kind in index tree; do
    test_git_comparison_failure "$kind"
  done
  for kind in \
    untracked bytecode shadow empty-ignored-directory assume-unchanged skip-worktree \
    staged mode symlink unreadable digest-read-error missing; do
    test_source_checkout_change_is_rejected "$kind"
  done
  test_ambient_python_packages_are_excluded
  test_marker_children_ignore_caller_directory
  test_failed_preflight_invalidates_reused_results
  test_source_contained_result_request_preserves_source
  test_result_links_do_not_mutate_source
  test_source_identity_rejection
  test_checker_failure_propagation "$scratch_directory/missing" "TMPDIR is unavailable"
  test_checker_failure_propagation "$source_root" "TMPDIR must be outside the source checkout"
  local -a source_inputs=(
    adapters/fido-custody-v1.md
    adapters/fido_custody.py
    conformance/check-fido-custody.py
    conformance/test_support.py
    sacrysty_runtime/__init__.py
    sacrysty_runtime/process_groups.py
    sacrysty_runtime/strict_json.py
  )
  test_tracked_source_edits_are_rejected "${source_inputs[@]}"
  local input
  for input in "${source_inputs[@]}"; do
    test_expected_sha256_mismatch_is_rejected "$input"
  done
  test_source_change_after_preflight_fails_run ignored
  test_source_change_after_preflight_fails_run index
  test_source_change_after_preflight_fails_run head
  test_successful_candidate_run_records_observations
  printf 'fido custody qualification runner tests passed\n'
}

main "$@"
