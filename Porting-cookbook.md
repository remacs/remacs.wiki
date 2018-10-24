# The

NewIntro goal of this document is to provide guidance for the developer when
porting code from Emacs C code to Rust. Be sure to read [CONTRIBUTING.md](https://github.com/Wilfred/remacs/blob/master/CONTRIBUTING.md) for details on the style of the Rust code and what makes great pull requests.

## Porting Elisp Primitive Functions: Walk-through

Let's look at porting `numberp` to Rust.

First, make sure you have configured and built Remacs on your
system. You'll probably want to generate TAGS too, so you can jump to
definitions of C functions.

This is the definition of `numberp`:

``` c
DEFUN ("numberp", Fnumberp, Snumberp, 1, 1, 0,
       doc: /* Return t if OBJECT is a number (floating point or integer).  */
       attributes: const)
  (Lisp_Object object)
{
  if (NUMBERP (object))
    return Qt;
  else
    return Qnil;
}
```

The `DEFUN` macro, in addition to defining a function `Fnumberp`, also
creates a static struct `Snumberp` that describes the function for Emacs'
Lisp interpreter.

In Rust, we define a `numberp` function that does the actual work then use
an attribute (implemented as a procedural macro) named `lisp_fn` that
handles these definitions for us:

``` rust
// This is the function that gets called when
// we call numberp in elisp.
//
// `lisp_fn` defines a wrapper function that calls numberp with
// LispObject values. It also declares a struct that we can pass to
// defsubr so the elisp interpreter knows about this function.

/// Return t if OBJECT is a number (floating point or integer).
#[lisp_fn]
pub fn numberp(object: LispObject) -> bool {
    object.is_number()
}
```

The elisp name of the function is derived from the Rust name, with
underscores replaced by hyphens.  If that is not possible (like for
the function `+`), you can give an elisp name as an argument to
`lisp_fn`, like `#[lisp_fn(name = "+")]`.

Optional arguments are also possible: to make the minimum number of
arguments from elisp different from the number of Rust arguments,
pass a `min = "n"` argument. Any parameter after `n` can be either
an `Option` wrapped type or a LispObject. The value will be `None` in
the former case and `nil` in the latter.

The docstring of the function should be the same as the docstring
in the C code. (Don't wonder about it being a comment there, Emacs
has some magic that extracts it into a separate file.)

Finally, delete the old C definition.

You're done! Compile Remacs, try your function with `M-x ielm`, and
open a pull request. Fame and glory await!

## Porting Widely Used C Functions

If a Rust function replaces a C function that is used elsewhere in
the C codebase, it needs to be exported. If the function is not a Lisp
function (i.e. doesn't use the `#[lisp_fn]` macro), you need to
manually mark it as `#[no_mangle]` and `extern "C"` to be exported
with the correct ABI. The build scripts handle the export automatically
however you need to maintain an entry in a C header to keep the compilation
happy.

## Source code style guide

In order to pass Travis checks on pull requests, the source has to
be formatted according to the default style of `rustfmt-nightly`.
Check the `.travis.yml` to see what version we are currently using.
To do that, install `rustfmt`:

```
$ cargo install rustfmt-nightly
```

Please note that this is not the old `-nightly` version of the
`rustfmt` crate, 0.9.0. It is a different crate with a lower version
number which is in fact newer. See
https://users.rust-lang.org/t/rustfmt-releases/11357 and the linked
blog post for details. In short, `rustfmt` is being written with a new
API which only supports nightly at the moment and the split crate
situation will be resolved eventually.

Then you can run this in the checkout root to reformat all Rust code:

```
$ make rustfmt
```

## Writing tests
Add new tests to `test/rust_src/src/<filename>-tests.el`. There are good examples in the directory to follow.
In general, there should be at least one test function for each Rust function. This function should be a 'smoke' test. Does the Rust call succeed for common values? Does it fail for common values? More complex tests or tests that involve several lisp functions should be defined in a function named after what the test is trying to validate.

As an example here is how the `if` function is tested:

    (ert-deftest eval-tests--if-base ()
      "Check (if) base cases"
      (should-error (eval '(if)) :type 'wrong-number-of-arguments)
      (should (eq (if t 'a) 'a))
      (should (eq (if t 'a 'b) 'a))
      (should (eq (if nil 'a) nil))
      (should (eq (if nil 'a 'b) 'b))
      (should (eq (if t 'a (error "Not evaluated!")) 'a))
      (should (eq (if nil (error "Not evaluated!") 'a) 'a)))
    
    (ert-deftest eval-tests--if-dot-string ()
      "Check that Emacs rejects (if . \"string\")."
      (should-error (eval '(if . "abc")) :type 'wrong-type-argument)
      (let ((if-tail (list '(setcdr if-tail "abc") t)))
        (should-error (eval (cons 'if if-tail))))
      (let ((if-tail (list '(progn (setcdr if-tail "abc") nil) t)))
        (should-error (eval (cons 'if if-tail)))))

## Running tests

Run elisp and Rust tests in toplevel directory. If run in a subdirectory,
only run the tests in that directory.

* `make check`
  Run all tests as defined in the directory. Expensive tests are
  suppressed. The result of the tests for <filename>.el is stored in
  <filename>.log.

* `make check-maybe`
  Like "make check", but run only the tests for files that have been
  modified since the last build.

## Rust Porting Tips

### C Functions

When writing a Rust version of a C function, give it the same name and
same arguments. If this isn't appropriate, docstrings should say the
equivalent C function to help future porters.

For example, `make_natnum` mentions that it can be used
in place of `XSETFASTINT`.

### C Macros

For C macros, we try to define a fairly equivalent Rust
function. The docstring should mention the original macro name.
Sometimes C macros become Rust macros.

Since the Rust function is not a drop-in replacement, we prefer Rust
naming conventions for the new function.

For the checked arithmetic macros (`INT_ADD_WRAPV`,
`INT_MULTIPLY_WRAPV` and so on), you can simply use `.checked_add`,
`.checked_mul` from the Rust stdlib.

### It is ok to use the `Qfoo` constants
Sometimes we need to convert them into `LispObject` using `from_raw`. But sometimes it is better to leave them in their C form. It depends on how they are used in the function. For instance, there is `eq_raw` defined on `LispObject` so there is no reason to convert `Qfoo` just to compare it. Or if you want to compare a `Lisp_Object` to `Qnil` or `Qt` then just compare them directly instead of first converting the object into `LispObject`.

### It is preferred to simply return instead of using `if` or `match`
Use:

    foo.is_nil()

Instead of

    if foo.is_nil() {
        Qt
    } else {
        Qnil
    }

### Assertions

`eassert` in Emacs C should be `debug_assert!` in Rust.

### Safety

`LispObject` values may represent pointers, so the usual safety
concerns of raw pointers apply.

If you can break memory safety by passing a valid value to a function,
then it should be marked as `unsafe`. For example:

``` rust
// This function is unsafe because it's dereferencing the car
// of a cons cell. If `object` is not a cons cell, we'll dereference
// an invalid pointer.
unsafe fn XCAR(object: LispObject) -> LispObject {
    (*XCONS(object)).car
}

// This function is safe because it preserves the contract
// of XCAR: it only passes valid cons cells. We just use
// unsafe blocks instead.
fn car(object: LispObject) -> LispObject {
    if CONSP(object) {
        unsafe {
            XCAR(object)
        }
    } else if NILP(object) {
        Qnil
    } else {
        unsafe {
            wrong_type_argument(Qlistp, object)
        }
    }
}
```

### Code layout

```
- remacs
    - src                C Source
    - rust_src           Yup, the Rust code
        - remacs-lib     helpers for docfile extraction
        - remacs-macros  home of the lisp_fn macro and support tools
        - remacs-sys     the bridge between C and Rust
        - src            the core Rust code
```

# Recipes
## Lisp_Object and LispObject

`Lisp_Objects` are really an integer aka `EMACS_INT` in C and `EmacsInt`.
`LispObject` is a Rust construct that provides methods to help interact with one.

### Making an object

`LispObject::from(foo)` unless it is a number or a `Lisp_Object`. Then use
`from_fixnum` or `from_natnum` for numbers and `from_raw` for `Lisp_Object`.

### EQ

If `foo` and `bar` are both LispObjects then:

`EQ(foo, bar)` -> `foo.eq(bar)`

## DEFUN
### Minimum args, maximum args, and intspec

`2,2,0` means "minimum of 2, maximum of 2, not interactive"
`1,2,0` means "minimum of 1, maximum of 2, not interactive"
`1,2,"b"` means "minimum of 1, maximum of 2, interactive, takes the name of a buffer"

(Explanation of interactive codes)[https://www.gnu.org/software/emacs/manual/html_node/elisp/Interactive-Codes.html]

`1,2,"i"` would look like this in Rust:

``` rust
#[lisp_fn(min = "1", intspec = "i")]
```
## Calling lisp functions.
### call0 .. call8
The `call!` macro replaces all of these C functions. There is also `call_raw!` which can be used if all of the parameters are `Lisp_Object` instead of `LispObject`.

## Numbers

There are two types of Integers in Emacs Lisp -- Fixnums and Natnums. A fixnum
is equivalent to a i64/i32 in Rust and a natnum is u64/u32. In general, use a fixnum
unless there is a reason to use a natnum. A fixnum is represented by a `EmacsInt` and
natnum by a `EmacsUint`.

### Fixnum

`XSETINT(num)` -> `LispObject::from_fixnum(num)`

`CHECK_NUMBER_COERCE_MARKER(x)` -> `x.as_fixnum_coerce_marker_or_error()`

### Natnum

`XSETFASTINT(num)` -> `LispObject::from_natnum(num)`

## Cons objects
### CONSP

`CONSP(obj)` -> `obj.is_cons()`

### XCAR and XCDR

`XCAR(obj)` -> `obj.as_cons().unwrap().car()` same process for `XCDR`

## Loops
### CAR

``` c
for (Lisp_Object tail = thing; CONSP (tail); tail = XCDR (tail))
{
    func(XCAR(tail));
}
```

becomes

``` rust
for i in thing.iter_cars() {
    func(i);
}
```

### CDR

``` c
for (Lisp_Object tail = thing; CONSP (tail); tail = XCDR (tail))
{
    func(XCAR(tail), XCDR(tail));
}
```

becomes

``` rust
for i in thing.iter_tails() {
    let (head, tail) = i.as_tuple();
    func(head, tail);
}
```
## Lists
### list1 .. list5
These C functions have been replaced by a Rust macro `list!` defined in `eval_macros.rs`.

## Windows

### Macros

`WINDOW_LEAF_P(window)` -> `window.is_live()`

`WINDOW_VALID_P(window)` -> `window.is_valid()`

### Functions

`decode_any_window(window)` -> `window_or_selected(window)`

`decode_live_window(window)` -> `window_live_or_selected(window)`

`decode_valid_window(window)` -> `window_valid_or_selected(window)`

## Frames

### Functions

`decode_any_frame(frame)` -> `frame_or_selected(frame)`

`decode_live_frame(frame)` -> `frame_live_or_selected(frame)`

# Glossary
* elt: short for element
