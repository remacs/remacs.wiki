**Table of Contents**

- [Intro](#intro)
- [Lisp Functions](#lisp-functions)
    - [Names](#names)
    - [Minimum args and maximum args](#Minimum-args-and-maximum-args)
    - [Function signature](#Function-signature)
    - [Intspec](#intspec)
    - [Unevalled](#unevalled)
- [Types](#types)
    - [LispObject and Lisp_Object](#LispObject-and-Lisp_Object)
    - [Numbers](#numbers)
- [Porting Tips](#porting-tips)
    - [C Macros](#c-macros)
    - [Widely used functions and macros](#funcs-and-macros)
        - [Numbers](#numbers)
        - [Windows](#windows)
        - [Frames](#frames)
- [Safety](#safety)
- [Rustfmt](#rustfmt)
- [Tests](#tests)
    - [Running tests](#running-tests)
    - [Writing tests](#writing-tests)


# Intro

The goal of this document is to provide guidance for the developer when
porting code from Emacs C code to Rust. Be sure to read [CONTRIBUTING.md](https://github.com/Wilfred/remacs/blob/master/CONTRIBUTING.md) for details on the style of the Rust code and what makes great pull requests.


# Lisp Functions

## Names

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

## Minimum args and maximum args

``` c
DEFUN ("buffer-size", Fbuffer_size, Sbuffer_size, 0, 1, 0,
```
       
`0,1,0` means "minimum of 1, maximum of 2 and 0 for no intspec"

In rust:

``` rust
#[lisp_fn(min = "1")]
```

## Function signature

This section is copied from the blog post http://db48x.net/rust-remacs-2018/

The first thing to look at is the C implementation for the atan function. It takes an optional second argument, which makes it interesting. The complicated mathematical bits, on the other hand, are handled by the standard library. This allows us to focus on the porting process without getting distracted by the math.

The Lisp values we are given as arguments are tagged pointers; in this case they are pointers to doubles. The code has to check the tag and follow the pointer to retrieve the real values. Note that this code invokes a C macro (called DEFUN) that reduces some of the boilerplate. The macro declares a static varable called Satan that holds the metadata the Lisp compiler will need in order to successfully call this function, such as the docstring and the pointer to the Fatan function, which is what the C implementation is named:

``` c
DEFUN ("atan", Fatan, Satan, 1, 2, 0,
       doc: /* Return the inverse tangent of the arguments.
If only one argument Y is given, return the inverse tangent of Y.
If two arguments Y and X are given, return the inverse tangent of Y
divided by X, i.e. the angle in radians between the vector (X, Y)
and the x-axis.  */)
  (Lisp_Object y, Lisp_Object x)
{
  double d = extract_float (y);
f (NILP (x))
    d = atan (d);
  else
    {
      double d2 = extract_float (x);
      d = atan2 (d, d2);
    }
  return make_float (d);
}
```

extract_float checks the tag (signalling an "invalid argument" error if it's not the tag for a double), and returns the actual value. NILP checks to see if the tag indicates that this is a null value, indicating that the user didn't supply a second argument at all.

Next take a look at the current Rust implementation. It must also take an optional argument, and it also invokes a (Rust) macro to reduce the boilerplate of declaring the static data for the function. However, it also takes care of all of the type conversions and checks that we need to do in order to handle the arguments and return value:

``` rust
/// Return the inverse tangent of the arguments.
/// If only one argument Y is given, return the inverse tangent of Y.
/// If two arguments Y and X are given, return the inverse tangent of Y
/// divided by X, i.e. the angle in radians between the vector (X, Y)
/// and the x-axis
#[lisp_fn(min = "1")]
pub fn atan(y: EmacsDouble, x: Option<EmacsDouble>) -> EmacsDouble {
    match x {
        None => y.atan(),
        Some(x) => y.atan2(x)
    }
}
```

You can see that we don't have to check to see if our arguments are of the correct type; the code generated by the lisp_fn macro does this for us. We also asked for the second argument to be an Option<EmacsDouble>; this is the Rust type for a value which is either a valid double or isn't specified at all. We use a match statement to handle both cases.

This code is so much better that it's hard to believe just how simple the implementation of the macro is. It just calls .into() on the arguments and the return value; the compiler does the rest when it dispatches this method call to the correct implementation.

## Intspec

``` c
DEFUN ("goto-char", Fgoto_char, Sgoto_char, 1, 1, "NGoto char: ",
```

``` rust
#[lisp_fn(intspec = "NGoto char: ")]
```

(Explanation of interactive codes)[https://www.gnu.org/software/emacs/manual/html_node/elisp/Interactive-Codes.html]

## Unevalled

``` c
DEFUN ("quote", Fquote, Squote, 1, UNEVALLED, 0,
```

``` rust
#[lisp_fn(unevalled = "true")]
```

# Types

## LispObject and Lisp_Object

`Lisp_Objects` are really an integer aka `EMACS_INT` in C and `EmacsInt` in rust.
`LispObject` is a Rust construct that provides methods to help interact with one.

## Numbers

There are two types of Integers in Emacs Lisp -- Fixnums and Natnums. A fixnum
is equivalent to a i64/i32 in Rust and a natnum is u64/u32. In general, use a fixnum
unless there is a reason to use a natnum. A fixnum is represented by a `EmacsInt` and
natnum by a `EmacsUint`.

# Porting tips

## C Macros

For C macros, we try to define a fairly equivalent Rust
function. The docstring should mention the original macro name.
Sometimes C macros become Rust macros.

Since the Rust function is not a drop-in replacement, we prefer Rust
naming conventions for the new function.

For the checked arithmetic macros (`INT_ADD_WRAPV`,
`INT_MULTIPLY_WRAPV` and so on), you can simply use `.checked_add`,
`.checked_mul` from the Rust stdlib.

## Widely used functions and macros

### Numbers

`XSETINT(num)` -> `LispObject::from_fixnum(num)`

`XSETFASTINT(num)` -> `LispObject::from_natnum(num)`

`CHECK_NUMBER_COERCE_MARKER(x)` -> `x.as_fixnum_coerce_marker_or_error()`

### Windows

`WINDOW_LEAF_P(window)` -> `window.is_live()`

`WINDOW_VALID_P(window)` -> `window.is_valid()`

`decode_any_window(window)` -> `window_or_selected(window)`

`decode_live_window(window)` -> `window_live_or_selected(window)`

`decode_valid_window(window)` -> `window_valid_or_selected(window)`

### Frames

`decode_any_frame(frame)` -> `frame_or_selected(frame)`

`decode_live_frame(frame)` -> `frame_live_or_selected(frame)`

## Misc

`eassert` in Emacs C should be `debug_assert!` in Rust.

`emacs_abort()` in Emacs C should be `panic!("reason for panicking")`
in Rust.

# Safety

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

# Code layout

```
- remacs
    - src                C Source
    - rust_src           Yup, the Rust code
        - remacs-lib     helpers for docfile extraction
        - remacs-macros  home of the lisp_fn macro and support tools
        - remacs-sys     the bridge between C and Rust
        - src            the core Rust code
```

# Rustfmt

In order to pass Travis checks on pull requests, the source has to be
formatted according to the default style of `rustfmt`, as packaged
with the Rust nightly in `rust-toolchain`.  To do that, install
`rustfmt`:

```
$ rustup component add rustfmt-preview
```

Make sure you uninstall the crate version of `rustfmt` first; The new
component will install its own set of binaries.

```
$ cargo uninstall rustfmt
$ cargo uninstall rustfmt-nightly
```

Then you can run this in the checkout root to reformat all Rust code:

```
$ make rustfmt
```

# Tests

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

## Writing tests

Add new tests to `test/rust_src/src/<filename>-tests.el`. There are good examples in the directory to follow.
In general, there should be at least one test function for each Rust function. This function should be a 'smoke' test. Does the Rust call succeed for common values? Does it fail for common values? More complex tests or tests that involve several lisp functions should be defined in a function named after what the test is trying to validate.

As an example here is how the `if` function is tested:

``` emacs-lisp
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
```

# Glossary
* elt: short for element
