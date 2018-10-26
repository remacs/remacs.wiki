<!-- markdown-toc start - Don't edit this section. Run M-x markdown-toc-refresh-toc -->
**Table of Contents**

- [Intro](#intro)
- [LispObject and Lisp_Object](#lispobject-and-lispobject)
- [EmacsInt and EMACS_INT](#emacsint-and-emacsint)
- [Lisp_Type](#lisptype)
    - [Symbols](#symbols)
    - [Misc](#misc)
    - [Integers](#integers)
    - [Strings](#strings)
    - [Vector-like](#vector-like)
        - [Vectorlike Header](#vectorlike-header)
        - [Pseudovectors](#pseudovectors)
    - [Lisp Cons](#lisp-cons)
    - [Lisp Float](#lisp-float)
- [Lisp_Misc_Type](#lispmisctype)
- [Additional remacs types](#additional-remacs-types)

<!-- markdown-toc end -->

# Intro
# LispObject and Lisp_Object

`Lisp_Objects` is an integer aka `EMACS_INT` in C and `EmacsInt` in rust.
It is also used as a pointer and bitmasking is used to add extra data to the Lisp_Object. 

`LispObject` is a Rust construct that provides methods to help interact with one.

# EmacsInt and EMACS_INT

There are two types of Integers in Emacs Lisp -- Fixnums and Natnums. A fixnum
is equivalent to a i64/i32 in Rust and a natnum is u64/u32. In general, use a fixnum
unless there is a reason to use a natnum. A fixnum is represented by a `EmacsInt` and
natnum by a `EmacsUint`.

# Lisp_Type
## Symbols
## Misc
## Integers
## Strings
## Vector-like
### Vectorlike Header

``` c
/* Header of vector-like objects.  This documents the layout constraints on
   vectors and pseudovectors (objects of PVEC_xxx subtype).  It also prevents
   compilers from being fooled by Emacs's type punning: XSETPSEUDOVECTOR
   and PSEUDOVECTORP cast their pointers to struct vectorlike_header *,
   because when two such pointers potentially alias, a compiler won't
   incorrectly reorder loads and stores to their size fields.  See
   Bug#8546.  */
struct vectorlike_header
  {
    /* The only field contains various pieces of information:
       - The MSB (ARRAY_MARK_FLAG) holds the gcmarkbit.
       - The next bit (PSEUDOVECTOR_FLAG) indicates whether this is a plain
         vector (0) or a pseudovector (1).
       - If PSEUDOVECTOR_FLAG is 0, the rest holds the size (number
         of slots) of the vector.
       - If PSEUDOVECTOR_FLAG is 1, the rest is subdivided into three fields:
    	 - a) pseudovector subtype held in PVEC_TYPE_MASK field;
    	 - b) number of Lisp_Objects slots at the beginning of the object
    	   held in PSEUDOVECTOR_SIZE_MASK field.  These objects are always
    	   traced by the GC;
    	 - c) size of the rest fields held in PSEUDOVECTOR_REST_MASK and
    	   measured in word_size units.  Rest fields may also include
    	   Lisp_Objects, but these objects usually needs some special treatment
    	   during GC.
    	 There are some exceptions.  For PVEC_FREE, b) is always zero.  For
    	 PVEC_BOOL_VECTOR and PVEC_SUBR, both b) and c) are always zero.
    	 Current layout limits the pseudovectors to 63 PVEC_xxx subtypes,
    	 4095 Lisp_Objects in GC-ed area and 4095 word-sized other slots.  */
    ptrdiff_t size;
    };
```

### Pseudovectors

``` c
/* In a pseudovector, the size field actually contains a word with one
   PSEUDOVECTOR_FLAG bit set, and one of the following values extracted
   with PVEC_TYPE_MASK to indicate the actual type.  */
enum pvec_type
{
  PVEC_NORMAL_VECTOR,
  PVEC_FREE,
  PVEC_PROCESS,
  PVEC_FRAME,
  PVEC_WINDOW,
  PVEC_BOOL_VECTOR,
  PVEC_BUFFER,
  PVEC_HASH_TABLE,
  PVEC_TERMINAL,
  PVEC_WINDOW_CONFIGURATION,
  PVEC_SUBR,
  PVEC_OTHER,            /* Should never be visible to Elisp code.  */
  PVEC_XWIDGET,
  PVEC_XWIDGET_VIEW,
  PVEC_THREAD,
  PVEC_MUTEX,
  PVEC_CONDVAR,
  PVEC_MODULE_FUNCTION,

  /* These should be last, check internal_equal to see why.  */
  PVEC_COMPILED,
  PVEC_CHAR_TABLE,
  PVEC_SUB_CHAR_TABLE,
  PVEC_RECORD,
  PVEC_FONT /* Should be last because it's used for range checking.  */
};
```

## Lisp Cons
## Lisp Float
# Lisp_Misc_Type
# Additional remacs types
