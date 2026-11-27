#include <stdio.h>
#include <string.h>

#include "../include/url_utils.h"


/*
    Check whether a URL is already
    an absolute HTTP/HTTPS URL.
*/
int is_absolute_url(
    const char *url
)
{
    if (
        strncmp(
            url,
            "http://",
            7
        ) == 0
    )
    {
        return 1;
    }

    if (
        strncmp(
            url,
            "https://",
            8
        ) == 0
    )
    {
        return 1;
    }

    return 0;
}


/*
    Extract the origin:

    https://example.com

    from:

    https://example.com/page/about
*/
void get_origin(
    const char *base_url,
    char *origin,
    int origin_size
)
{
    int start = 0;

    int end;


    /*
        Skip protocol.
    */
    if (
        strncmp(
            base_url,
            "https://",
            8
        ) == 0
    )
    {
        start = 8;
    }
    else if (
        strncmp(
            base_url,
            "http://",
            7
        ) == 0
    )
    {
        start = 7;
    }


    /*
        Find first slash after domain.
    */
    end = start;

    while (
        base_url[end] != '\0' &&
        base_url[end] != '/'
    )
    {
        end++;
    }


    int length = end;


    if (
        length >= origin_size
    )
    {
        length = origin_size - 1;
    }


    strncpy(
        origin,
        base_url,
        length
    );

    origin[length] = '\0';
}


/*
    Get the directory of a URL.

    Example:

    https://example.com/products/item.html

    becomes:

    https://example.com/products/
*/
void get_directory(
    const char *base_url,
    char *directory,
    int directory_size
)
{
    strncpy(
        directory,
        base_url,
        directory_size - 1
    );

    directory[
        directory_size - 1
    ] = '\0';


    char *last_slash =
        strrchr(
            directory,
            '/'
        );


    if (
        last_slash != NULL
    )
    {
        last_slash[1] = '\0';
    }
}


/*
    Normalize a URL.

    Examples:

    Absolute:
    https://example.com/about

    Root-relative:
    /about

    Relative:
    contact.html
*/
void normalize_url(
    const char *base_url,
    const char *link,
    char *result,
    int result_size
)
{
    /*
        Empty link.
    */
    if (
        link == NULL ||
        strlen(link) == 0
    )
    {
        result[0] = '\0';

        return;
    }


    /*
        Ignore fragments.
    */
    if (
        link[0] == '#'
    )
    {
        result[0] = '\0';

        return;
    }


    /*
        Already absolute URL.
    */
    if (
        is_absolute_url(link)
    )
    {
        strncpy(
            result,
            link,
            result_size - 1
        );

        result[
            result_size - 1
        ] = '\0';

        return;
    }


    /*
        Root-relative URL.

        Example:

        /about

        +
        
        https://example.com

        =

        https://example.com/about
    */
    if (
        link[0] == '/'
    )
    {
        char origin[MAX_URL_LENGTH];


        get_origin(
            base_url,
            origin,
            sizeof(origin)
        );


        snprintf(
            result,
            result_size,
            "%s%s",
            origin,
            link
        );

        return;
    }


    /*
        Normal relative URL.

        Example:

        contact.html

        +
        
        https://example.com/about/

        =

        https://example.com/about/contact.html
    */
    char directory[MAX_URL_LENGTH];


    get_directory(
        base_url,
        directory,
        sizeof(directory)
    );


    snprintf(
        result,
        result_size,
        "%s%s",
        directory,
        link
    );
}