#include <stdio.h>

#include "../include/url_utils.h"


int main()
{
    char result[MAX_URL_LENGTH];


    printf(
        "====================================\n"
    );

    printf(
        "          URL NORMALIZER TEST\n"
    );

    printf(
        "====================================\n\n"
    );


    /*
        Test 1
    */
    normalize_url(
        "https://example.com",
        "https://google.com",
        result,
        sizeof(result)
    );

    printf(
        "Test 1:\n%s\n\n",
        result
    );


    /*
        Test 2
    */
    normalize_url(
        "https://example.com",
        "/about",
        result,
        sizeof(result)
    );

    printf(
        "Test 2:\n%s\n\n",
        result
    );


    /*
        Test 3
    */
    normalize_url(
        "https://example.com/products/",
        "phone.html",
        result,
        sizeof(result)
    );

    printf(
        "Test 3:\n%s\n\n",
        result
    );


    /*
        Test 4
    */
    normalize_url(
        "https://example.com/products/item.html",
        "/contact",
        result,
        sizeof(result)
    );

    printf(
        "Test 4:\n%s\n\n",
        result
    );


    /*
        Test 5
    */
    normalize_url(
        "https://example.com",
        "#section",
        result,
        sizeof(result)
    );

    printf(
        "Test 5:\n");

    if (result[0] == '\0')
    {
        printf(
            "Ignored fragment\n"
        );
    }
    else
    {
        printf(
            "%s\n",
            result
        );
    }


    return 0;
}