#!/usr/bin/env bash
set -euo pipefail

readonly expected_source_revision=ea007199f91bb907837a45dda2d6aedd9a13dc68
readonly checkout_guidance='Use a fresh checkout of the pinned revision.'
readonly checker_launcher='import importlib
import importlib.machinery
import pathlib
import runpy
import sys
import types

root = pathlib.Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
for package_name in ("adapters", "conformance"):
    package_path = root / package_name
    package_spec = importlib.machinery.ModuleSpec(
        package_name,
        loader=None,
        is_package=True,
    )
    package_spec.submodule_search_locations = [str(package_path)]
    package = types.ModuleType(package_name)
    package.__package__ = package_name
    package.__path__ = [str(package_path)]
    package.__spec__ = package_spec
    sys.modules[package_name] = package
expected_modules = {
    "adapters.fido_custody": "adapters/fido_custody.py",
    "conformance.test_support": "conformance/test_support.py",
    "sacrysty_runtime": "sacrysty_runtime/__init__.py",
    "sacrysty_runtime.process_groups": "sacrysty_runtime/process_groups.py",
    "sacrysty_runtime.strict_json": "sacrysty_runtime/strict_json.py",
}
for module_name, relative_path in expected_modules.items():
    module = importlib.import_module(module_name)
    module_file = getattr(module, "__file__", None)
    if module_file is None:
        raise RuntimeError(f"project module origin unavailable: {module_name}")
    observed_path = pathlib.Path(module_file).resolve()
    expected_path = (root / relative_path).resolve()
    if observed_path != expected_path:
        raise RuntimeError(
            f"project module origin mismatch for {module_name}: "
            f"expected {expected_path}, observed {observed_path}"
        )
runpy.run_path(
    str(root / "conformance/check-fido-custody.py"),
    run_name="__main__",
)
'

# Refuse a working copy that differs from the committed implementation file, so a
# result never attributes an uncommitted edit to the commit.
require_committed_bytes() {
  local path=$1 working_copy=$2
  if ! git --no-replace-objects -C "$implementation_root" cat-file blob "$implementation_revision:$path" |
    cmp -s - "$working_copy"; then
    printf 'implementation blob mismatch: %s\n' "$path" >&2
    return 1
  fi
}

# Print the SHA-256 of an implementation file's committed bytes.
committed_file_digest() {
  require_committed_bytes "$1" "$implementation_root/$1" || return
  git --no-replace-objects -C "$implementation_root" cat-file blob "$implementation_revision:$1" |
    "$python_executable" -I -S -B -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())'
}

# Refuse a line break here: command substitution drops a final one from the
# printed path, which can then name another directory.
canonicalize_path() {
  "$python_executable" -I -S -B - "$1" <<'PY'
import pathlib
import sys

path = str(pathlib.Path(sys.argv[1]).resolve(strict=False))
if "\n" in path:
    sys.exit("result directory path must not contain a line break")
print(path)
PY
}

# Refuse result storage inside the checkout that encloses the source. Compare
# filesystem identities, because a path can differ from the root only in case.
check_result_parent() {
  "$python_executable" -I -S -B - "$resolved_source_root" "$1" <<'PY'
import os
import pathlib
import subprocess
import sys


def ancestry(path):
    path = pathlib.Path(path)
    return (path, *path.parents)


def exists(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


source, parent = sys.argv[1:]
try:
    protected = [os.stat(source)]
    # Git ends the path with one line break. Any other belongs to the name.
    reported_root = subprocess.run(
        ["git", "-C", source, "rev-parse", "--show-toplevel"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ).stdout[:-1]
    if os.path.isdir(reported_root):
        protected.append(os.stat(reported_root))
    # Git reports no root for a damaged or distrusted checkout, and core.worktree
    # can name another directory. Also protect each directory that holds a .git
    # entry, from the source up to the first entry that is a repository.
    for path in ancestry(source):
        entry = path / ".git"
        if not exists(entry):
            continue
        protected.append(path.stat())
        # Without -C, a Git that predates --resolve-git-dir can accept any entry.
        # Every Git that has -C also has that option, so an older one fails here.
        if subprocess.run(
            ["git", "-C", path, "rev-parse", "--resolve-git-dir", entry],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0:
            break
    for path in ancestry(parent):
        try:
            status = path.stat()
        except FileNotFoundError:
            continue
        if any(os.path.samestat(status, root) for root in protected):
            sys.exit("result storage must be outside the checkout that encloses the synthetic source")
except OSError:
    sys.exit("cannot establish the result storage boundary")
PY
}

invalidate_result_entry() {
  "$python_executable" -I -S -B - "$1" <<'PY'
import os
import stat
import sys

result_path = sys.argv[1]
try:
    status = os.lstat(result_path)
except FileNotFoundError:
    raise SystemExit(0)
if stat.S_ISDIR(status.st_mode):
    print("result file path is an existing directory", file=sys.stderr)
    raise SystemExit(1)
try:
    os.unlink(result_path)
except FileNotFoundError:
    pass
except IsADirectoryError:
    print("result file path is an existing directory", file=sys.stderr)
    raise SystemExit(1)
PY
}

# Source checks return a value on stdout or a reason on stderr. Add the recovery
# instruction here so a new failure in any check gets the same guidance.
check_source() {
  local reason status
  # Forward the value to the caller on fd 3 and capture only the diagnostic.
  if reason=$("$@" 2>&1 >&3); then
    if [[ -n $reason ]]; then
      printf '%s\n' "$reason" >&2
    fi
  else
    status=$?
    printf '%s. %s\n' "${reason:-source checkout verification failed}" "$checkout_guidance" >&2
    return "$status"
  fi
} 3>&1

resolve_source_directory() {
  if [[ ! -d $1 ]]; then
    printf 'source root must name an existing directory\n' >&2
    return 2
  fi
  # The final dot keeps a line break that ends the directory name.
  local directory
  if ! directory=$({ CDPATH='' cd -- "$1" && pwd -P && printf .; } 2>/dev/null); then
    printf 'cannot resolve source directory\n' >&2
    return 2
  fi
  directory=${directory%$'\n.'}
  if [[ $directory == *$'\n'* ]]; then
    printf 'source directory path must not contain a line break\n' >&2
    return 2
  fi
  printf '%s\n' "$directory"
}

read_source_revision() {
  local revision
  if ! revision=$(git --no-replace-objects -C "$source_root" rev-parse --verify 'HEAD^{commit}' 2>/dev/null); then
    printf 'cannot resolve source checkout HEAD\n' >&2
    return 1
  fi
  # The final dot keeps a line break that ends the reported name.
  if [[ $(git -C "$source_root" rev-parse --show-toplevel 2>/dev/null; printf .) != "$source_root"$'\n.' ]]; then
    printf 'source directory must be the Git worktree root\n' >&2
    return 1
  fi
  if [[ $revision != "$expected_source_revision" ]]; then
    printf 'source revision mismatch: expected %s, observed %s\n' "$expected_source_revision" "$revision" >&2
    return 1
  fi
  printf '%s\n' "$revision"
}

verify_source_digests() {
  "$python_executable" -I -S -B - "$source_root" <<'PY'
import hashlib
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
expected = {
    "adapters/fido-custody-v1.md": "3a2a8c4262c1a1876a596f9032b71bf9c7f4e08bb786c8eb980c8d691f71ad3c",
    "adapters/fido_custody.py": "93ad77be96df82d69f79d2016dcbaa2e113e34c24097776ac3c5d318d4b87eb7",
    "conformance/check-fido-custody.py": "083b63157ad2a3e79bb369de7be954a5f290eb110547a5b2bd026901c87d4395",
    "conformance/test_support.py": "53f8a6c30422031342ed47215ac5d9b91c0f1ab8d55defc306fdeb28e3cd1692",
    "sacrysty_runtime/__init__.py": "9a544524cda604a26f6451e1f81c14450d6e027487c5b6ee02401dfd24b8acf0",
    "sacrysty_runtime/process_groups.py": "024fe15f456e884b0be14060b2b08dc1a7873eecbf3a2257a9b0e86a105a4662",
    "sacrysty_runtime/strict_json.py": "6ac33fd9ea97c03b5a0dcb24a62cab599dc6fbf58703f343f96c48e3d526d79e",
}
for path, digest in expected.items():
    try:
        data = (root / path).read_bytes()
    except OSError:
        sys.exit(f"cannot read source checkout entry: {path}")
    observed = hashlib.sha256(data).hexdigest()
    if observed != digest:
        sys.exit(f"source digest mismatch for {path}: expected {digest}, observed {observed}")
print(json.dumps(expected))
PY
}

verify_source_checkout() {
  # A staged change still makes the checkout dirty even if the files match.
  git --no-replace-objects -C "$source_root" diff-index --quiet --cached "$expected_source_revision" -- 2>/dev/null || {
    if [[ $? == 1 ]]; then
      printf 'source checkout index differs from the pinned commit\n' >&2
    else
      printf 'cannot compare source checkout index with the pinned commit\n' >&2
    fi
    return 1
  }
  "$python_executable" -I -S -B - "$source_root" "$expected_source_revision" <<'PY'
import hashlib
import os
import pathlib
import stat
import subprocess
import sys

root = pathlib.Path(sys.argv[1])
# Compare the filesystem directly to the pinned tree, independently of the index
# and ignore rules. The pin contains only directories and regular files.
try:
    tree = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", root, "ls-tree", "--full-tree", "-rtz", sys.argv[2]],
        stderr=subprocess.DEVNULL,
    )
except (OSError, subprocess.CalledProcessError):
    sys.exit("cannot read pinned source tree")
expected = {}
for record in tree.split(b"\0")[:-1]:
    header, name = record.split(b"\t", 1)
    mode, _, oid = header.split()
    expected[os.fsdecode(name)] = (mode, oid)

directories = [root]
while directories:
    directory = directories.pop()
    path = directory
    try:
        for path in directory.iterdir():
            name = str(path.relative_to(root))
            if name == ".git":
                continue
            if name not in expected:
                sys.exit(f"unexpected source checkout entry: {name}")
            mode, oid = expected.pop(name)
            status = path.lstat()
            if stat.S_ISDIR(status.st_mode) and mode == b"040000":
                directories.append(path)
                continue
            file_mode = b"100755" if status.st_mode & stat.S_IXUSR else b"100644"
            if not stat.S_ISREG(status.st_mode) or mode != file_mode:
                sys.exit(f"source checkout mode mismatch: {name}")
            data = path.read_bytes()
            blob = b"blob %d\0" % len(data) + data
            if hashlib.sha1(blob).hexdigest().encode() != oid:
                sys.exit(f"source digest mismatch for {name}: differs from pinned Git blob")
    except OSError as error:
        name = pathlib.Path(error.filename or path).relative_to(root)
        sys.exit(f"cannot read source checkout entry: {name}")
if expected:
    sys.exit(f"missing source checkout entry: {min(expected)}")
PY
}

select_native_cpython() {
  local requested=$1
  local resolved magic

  if [[ $requested != /* ]]; then
    printf 'Python executable selection must be absolute\n' >&2
    return 2
  fi
  # The final dot keeps a line break that ends the file name.
  if ! resolved=$(realpath -- "$requested" && printf .); then
    printf 'Python executable selection cannot be resolved\n' >&2
    return 2
  fi
  resolved=${resolved%$'\n.'}
  if [[ $resolved == *$'\n'* ]]; then
    printf 'Python executable path must not contain a line break\n' >&2
    return 2
  fi
  if [[ ! -f $resolved || ! -x $resolved ]]; then
    printf 'Python executable selection must name an executable regular file\n' >&2
    return 2
  fi
  if ! magic=$(LC_ALL=C od -An -N4 -tx1 "$resolved" | tr -d '[:space:]'); then
    printf 'Python executable selection cannot be inspected\n' >&2
    return 2
  fi
  case $magic in
    7f454c46 | cafebabe | bebafeca | cafebabf | bfbafeca | feedface | cefaedfe | feedfacf | cffaedfe)
      ;;
    *)
      printf 'selected Python executable must be a native ELF or Mach-O file\n' >&2
      return 2
      ;;
  esac

  if ! "$resolved" -I -S -B - "$resolved" <<'PY'; then
import pathlib
import platform
import sys

selected = pathlib.Path(sys.argv[1]).resolve(strict=True)
invoked = pathlib.Path(sys.executable).resolve(strict=True)
if platform.python_implementation() != "CPython":
    raise RuntimeError("selected executable is not CPython")
if invoked != selected:
    raise RuntimeError(
        f"selected executable identity mismatch: selected {selected}, invoked {invoked}"
    )
PY
    printf 'selected native executable must directly identify as CPython\n' >&2
    return 2
  fi

  printf '%s\n' "$resolved"
}

main() {
  if (($# != 4)); then
    printf 'usage: %s SOURCE_ROOT RESULT_FILE EXPECTED_ARCH PYTHON_EXECUTABLE\n' "$0" >&2
    return 2
  fi

  # Source and implementation checks must inspect the selected checkouts,
  # not refs, objects, or an index substituted by the caller.
  unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE GIT_OBJECT_DIRECTORY \
    GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_REPLACE_REF_BASE GIT_SHALLOW_FILE \
    GIT_REF_STORAGE_FORMAT GIT_REFERENCE_BACKEND GIT_OBJECT_STORAGE_FORMAT

  local prerequisite
  for prerequisite in cmp git mkdir od realpath tr uname; do
    if ! command -v "$prerequisite" >/dev/null; then
      printf 'required command is unavailable: %s\n' "$prerequisite" >&2
      return 2
    fi
  done

  local source_root=$1
  local result_file=$2
  local expected_arch=$3
  local python_executable
  local script_path script_directory implementation_root
  local observed_source_revision observed_arch
  local implementation_revision workflow_file workflow_file_digest preparation_digest
  local workflow_revision workflow_ref result_parent result_name
  local prospective_result_parent resolved_result_parent resolved_result_file
  local resolved_source_root
  local normal_exit optimized_exit clean_after

  if ! python_executable=$(select_native_cpython "$4"); then
    return 2
  fi

  # This path begins with the implementation root, so one check covers both.
  script_path=$(realpath -- "${BASH_SOURCE[0]}" && printf .)
  script_path=${script_path%$'\n.'}
  if [[ $script_path == *$'\n'* ]]; then
    printf 'runner path must not contain a line break\n' >&2
    return 2
  fi
  script_directory=${script_path%/*}
  implementation_root=$(realpath -- "$script_directory/../..")

  resolved_source_root=$(check_source resolve_source_directory "$source_root")

  if [[ $result_file == */* ]]; then
    # The prefix of a file directly under / is empty.
    result_parent=${result_file%/*}
    result_parent=${result_parent:-/}
  else
    result_parent=.
  fi
  result_name=${result_file##*/}
  if [[ -z $result_name || $result_name == . || $result_name == .. ]]; then
    printf 'result file must name a file within its parent directory\n' >&2
    exit 1
  fi

  prospective_result_parent=$(canonicalize_path "$result_parent")
  check_result_parent "$prospective_result_parent"
  mkdir -p "$prospective_result_parent"
  resolved_result_parent=$(cd "$prospective_result_parent" && canonicalize_path .)
  check_result_parent "$resolved_result_parent"
  resolved_result_file="${resolved_result_parent%/}/$result_name"
  invalidate_result_entry "$resolved_result_file"

  source_root=$resolved_source_root
  observed_source_revision=$(check_source read_source_revision)
  check_source verify_source_checkout
  local verified_source_digests
  verified_source_digests=$(check_source verify_source_digests)

  observed_arch=$(uname -m)
  if [[ $observed_arch != "$expected_arch" ]]; then
    printf 'runner architecture mismatch: expected %s, observed %s\n' \
      "$expected_arch" "$observed_arch" >&2
    exit 1
  fi

  if [[ ${GITHUB_ACTIONS:-} == true ]]; then
    if [[ ${RUNNER_ENVIRONMENT:-} != github-hosted ]]; then
      printf 'qualification requires a GitHub-hosted runner\n' >&2
      exit 1
    fi
    if [[ -z ${ImageOS:-} || -z ${ImageVersion:-} ]]; then
      printf 'runner image identity is unavailable\n' >&2
      exit 1
    fi
    if [[ ${RUNNER_OS:-} != "${SACRYSTY_EXPECTED_RUNNER_OS:-}" ||
      ${RUNNER_ARCH:-} != "${SACRYSTY_EXPECTED_RUNNER_ARCH:-}" ]]; then
      printf 'GitHub runner OS or architecture does not match the workflow matrix\n' >&2
      exit 1
    fi
  fi

  implementation_revision=$(git -C "$implementation_root" rev-parse --verify "HEAD^{commit}")
  # Compare the script that is running, which can be a copy at another path.
  require_committed_bytes qualification/fido-custody/run-synthetic-ci.sh "$script_path"
  workflow_file="$implementation_root/.github/workflows/fido-custody-qualification.yml"
  if [[ ! -f $workflow_file ]]; then
    printf 'workflow file is unavailable in the implementation checkout\n' >&2
    exit 1
  fi
  workflow_file_digest=$(committed_file_digest .github/workflows/fido-custody-qualification.yml)
  preparation_digest=$(committed_file_digest qualification/fido-custody/preparation-2026-09-16.md)
  workflow_revision=${SACRYSTY_WORKFLOW_SHA:-$implementation_revision}
  workflow_ref=${SACRYSTY_WORKFLOW_REF:-local}
  if [[ -n ${SACRYSTY_WORKFLOW_SHA:-} && $implementation_revision != "$workflow_revision" ]]; then
    printf 'implementation revision mismatch: workflow %s, checkout %s\n' \
      "$workflow_revision" "$implementation_revision" >&2
    exit 1
  fi
  if [[ $workflow_revision == "$expected_source_revision" ]]; then
    printf 'workflow implementation and frozen synthetic source must be distinct\n' >&2
    exit 1
  fi

  export PYTHONDONTWRITEBYTECODE=1
  set +e
  "$python_executable" -I -S -B -c "$checker_launcher" "$source_root"
  normal_exit=$?
  "$python_executable" -I -S -B -O -c "$checker_launcher" "$source_root"
  optimized_exit=$?
  set -e

  if check_source read_source_revision >/dev/null && check_source verify_source_checkout; then
    clean_after=true
  else
    clean_after=false
  fi

  "$python_executable" -I -S -B - \
    "$resolved_result_file" \
    "$workflow_revision" \
    "$workflow_ref" \
    "$workflow_file_digest" \
    "$implementation_revision" \
    "$observed_source_revision" \
    "$expected_arch" \
    "$observed_arch" \
    "$normal_exit" \
    "$optimized_exit" \
    "$clean_after" \
    "$python_executable" \
    "$preparation_digest" \
    "$verified_source_digests" <<'PY'
import hashlib
import json
import os
import pathlib
import platform
import sys
import tempfile

(
    result_file,
    workflow_revision,
    workflow_ref,
    workflow_file_digest,
    implementation_revision,
    source_revision,
    expected_arch,
    observed_arch,
    normal_exit,
    optimized_exit,
    clean_after,
    python_executable,
    preparation_digest,
    verified_source_digests,
) = sys.argv[1:]

selected_executable = pathlib.Path(python_executable)
invoked_executable = pathlib.Path(sys.executable).resolve(strict=True)
if invoked_executable != selected_executable:
    raise RuntimeError("result emitter executable does not match the selected executable")

normal_exit = int(normal_exit)
optimized_exit = int(optimized_exit)
clean_after = clean_after == "true"
checks_passed = normal_exit == 0 and optimized_exit == 0 and clean_after
record = {
    "record_kind": "candidate-bound FIDO synthetic CI implementation evidence",
    "candidate_bound": True,
    "provisional": True,
    "outcome": "passed" if checks_passed else "failed",
    "workflow": {
        "revision": workflow_revision,
        "ref": workflow_ref,
        "file": ".github/workflows/fido-custody-qualification.yml",
        "file_sha256": workflow_file_digest,
        "implementation_revision": implementation_revision,
        "github_sha": os.environ.get("GITHUB_SHA", "local-unavailable"),
        "run_id": os.environ.get("GITHUB_RUN_ID", "local-unavailable"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", "local-unavailable"),
    },
    "source": {
        "revision": source_revision,
        "clean_before": True,
        "clean_after": clean_after,
        "sha256": json.loads(verified_source_digests),
    },
    "preparation_receipts": {
        "file": "qualification/fido-custody/preparation-2026-09-16.md",
        "file_sha256": preparation_digest,
        "historical_manifest_bytes": "unavailable",
        "scope": "Primary-source URLs and captured file identities are retained in the preparation report at the implementation revision. Historical cache manifests are unavailable; no manifest verification is claimed.",
    },
    "checks": {
        "normal_exit": normal_exit,
        "optimized_exit": optimized_exit,
    },
    "runner": {
        "expected_architecture": expected_arch,
        "observed_architecture": observed_arch,
        "runner_os": os.environ.get("RUNNER_OS", "local-unavailable"),
        "runner_arch": os.environ.get("RUNNER_ARCH", "local-unavailable"),
        "runner_environment": os.environ.get("RUNNER_ENVIRONMENT", "local"),
        "requested_label": os.environ.get("SACRYSTY_RUNNER_LABEL", "local-unavailable"),
        "image_os": os.environ.get("ImageOS", "unavailable"),
        "image_version": os.environ.get("ImageVersion", "unavailable"),
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
    },
    "python": {
        "executable": str(selected_executable),
        "implementation": platform.python_implementation(),
        "version": platform.python_version(),
        "version_detail": sys.version,
        "executable_sha256": hashlib.sha256(selected_executable.read_bytes()).hexdigest(),
    },
    "limits": [
        "Synthetic workers only; no real JSON worker, age plugin, or age executable was selected or run.",
        "No native FIDO library, authenticator, PIN, biometric, provider, keychain, personal host, custody state, release signing, or production path was exercised.",
        "A passing result does not qualify genesis, a custody implementation, hardware, provider behavior, personal adoption, or production use.",
        "Local execution is not GitHub-hosted or macOS evidence.",
        "The selected native CPython executable is trusted host/toolchain input; its native code is not attested or contained.",
        "A relevant source, workflow, runtime, platform, architecture, or runner-image change invalidates this result.",
    ],
}
result_path = pathlib.Path(result_file)
temporary_path = None
try:
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=result_path.parent,
        prefix=".fido-qualification-result.",
        delete=False,
    ) as temporary_file:
        temporary_path = pathlib.Path(temporary_file.name)
        temporary_file.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
    os.replace(temporary_path, result_path)
    temporary_path = None
finally:
    if temporary_path is not None:
        temporary_path.unlink(missing_ok=True)
PY

  printf 'candidate-bound provisional result: %s\n' "$result_file"
  if ((normal_exit != 0 || optimized_exit != 0)) || [[ $clean_after != true ]]; then
    return 1
  fi
}

main "$@"
