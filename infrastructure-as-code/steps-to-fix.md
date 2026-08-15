# Steps to Delete the 2nd Resource Without Affecting Other Resources

## 1. Problem Analysis & Count Index Mapping

In the original configuration:
```hcl
variable "files" {
  default = 5
}

resource "local_file" "foo" {
  count    = var.files
  content  = "# Some content for file ${count.index}"
  filename = "file${count.index}.txt"
}
```

Terraform manages instances using sequential integer indices derived from `count`:
* `local_file.foo[0]` -> `file0.txt` (content: `"# Some content for file 0"`)
* `local_file.foo[1]` -> `file1.txt` (content: `"# Some content for file 1"`)  <-- **Target for deletion (the 2nd resource)**
* `local_file.foo[2]` -> `file2.txt` (content: `"# Some content for file 2"`)
* `local_file.foo[3]` -> `file3.txt` (content: `"# Some content for file 3"`)
* `local_file.foo[4]` -> `file4.txt` (content: `"# Some content for file 4"`)

### Why simply changing `count = 4` fails:
* In Terraform, `count` instances are position-based arrays.
* Reducing `count` from 5 to 4 instructs Terraform to destroy the *highest index* (`local_file.foo[4]`, i.e., `file4.txt`), while leaving `local_file.foo[1]` intact.
* If one alters the naming logic without state refactoring, indices shift (`[2]` -> `[1]`, `[3]` -> `[2]`, etc.), causing destructive recreation/modification cycles across all subsequent resources.

---

## 2. Solution: Migration from `count` to `for_each` + State Surgery

`for_each` maps each instance to an immutable string key rather than a positional integer. By migrating indices to key strings (`"0"`, `"2"`, `"3"`, `"4"`), each resource maintains its distinct identity independently.

---

## 3. Step-by-Step Procedure & Commands

### Step 1: Initialize Terraform
Initialize the provider plugins:
```bash
terraform init
```

### Step 2: Migrate Retained Instances in State to `for_each` Keys
Use `terraform state mv` to re-key each resource instance from its numeric index to its string key:
```bash
terraform state mv 'local_file.foo[0]' 'local_file.foo["0"]'
terraform state mv 'local_file.foo[2]' 'local_file.foo["2"]'
terraform state mv 'local_file.foo[3]' 'local_file.foo["3"]'
terraform state mv 'local_file.foo[4]' 'local_file.foo["4"]'
```

### Step 3: Remove the 2nd Resource from Terraform State
Remove `local_file.foo[1]` from state management without triggering a plan destroy cycle:
```bash
terraform state rm 'local_file.foo[1]'
```

### Step 4: Delete the Physical File on Disk
Remove `file1.txt` from the filesystem:
```bash
rm file1.txt
# (or on Windows PowerShell: Remove-Item file1.txt)
```

### Step 5: Update `main.tf` Configuration
Update `main.tf` to define the map of remaining resources using `for_each`:
```hcl
variable "files" {
  type        = map(number)
  description = "Map of file identifiers to their numeric index values (excluding index 1)."
  default = {
    "0" = 0
    "2" = 2
    "3" = 3
    "4" = 4
  }
}

resource "local_file" "foo" {
  for_each = var.files
  content  = "# Some content for file ${each.value}"
  filename = "file${each.value}.txt"
}
```

### Step 6: Validate Configuration Syntax
```bash
terraform validate
```
*Expected Output: `Success! The configuration is valid.`*

### Step 7: Verify Zero Changes with `terraform plan`
```bash
terraform plan
```
*Expected Output:*
```
No changes. Your infrastructure matches the configuration.

Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

---

## 4. Verification & State Inspection

Running `terraform state list` confirms only the four intended resources are tracked:
```
local_file.foo["0"]
local_file.foo["2"]
local_file.foo["3"]
local_file.foo["4"]
```

Files on disk:
* `file0.txt` (Present, intact)
* `file1.txt` (Removed)
* `file2.txt` (Present, intact)
* `file3.txt` (Present, intact)
* `file4.txt` (Present, intact)