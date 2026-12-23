/* Prints the limits that GNU's test scripts ask for, as shell assignments. */
#include <float.h>
#include <limits.h>
#include <locale.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/types.h>

/* One past the largest value of a type, which no type may be wide enough to hold. */
static void past(char const *name, uintmax_t max)
{
    char digits[64];
    int n = snprintf(digits, sizeof digits, "%ju", max), i = n - 1;
    while (i >= 0 && digits[i] == '9') digits[i--] = '0';
    if (i >= 0) digits[i]++;
    printf("%s_OFLOW=%s%s\n", name, i < 0 ? "1" : "", digits);
}

#define SIGNED(name, min, max) \
    (printf("%s_MAX=%jd\n%s_MIN=%jd\n", name, (intmax_t)(max), name, (intmax_t)(min)), past(name, (uintmax_t)(max)), \
     printf("%s_UFLOW=-", name), printf("%ju\n", (uintmax_t)(max) + 2))
#define UNSIGNED(name, max) (printf("%s_MAX=%ju\n", name, (uintmax_t)(max)), past(name, (uintmax_t)(max)))
#define FLOATING(name, digits, min, max) printf("%s_MIN=%.*Lg\n%s_MAX=%.*Lg\n", name, digits, (long double)(min), name, digits, (long double)(max))

int main(void)
{
    setlocale(LC_ALL, "");
    SIGNED("INT", INT_MIN, INT_MAX);
    SIGNED("LONG", LONG_MIN, LONG_MAX);
    SIGNED("INTMAX", INTMAX_MIN, INTMAX_MAX);
    SIGNED("SSIZE", -SSIZE_MAX - 1, SSIZE_MAX);
    UNSIGNED("UINT", UINT_MAX);
    UNSIGNED("ULONG", ULONG_MAX);
    UNSIGNED("UINTMAX", UINTMAX_MAX);
    UNSIGNED("SIZE", SIZE_MAX);
    FLOATING("FLT", FLT_DECIMAL_DIG, FLT_MIN, FLT_MAX);
    FLOATING("DBL", DBL_DECIMAL_DIG, DBL_MIN, DBL_MAX);
    FLOATING("LDBL", LDBL_DECIMAL_DIG, LDBL_MIN, LDBL_MAX);
}
