#include <stdio.h>
#include <string.h>
#include <ctype.h>

#include "../include/html_parser.h"


/*
    Extract visible text from an HTML file.

    Removes:
    - HTML tags
    - CSS
    - JavaScript
*/
void extract_text(
    const char *input_file,
    const char *output_file
)
{
    FILE *input;
    FILE *output;

    input = fopen(input_file, "r");

    if (input == NULL)
    {
        printf("Could not open HTML file.\n");
        return;
    }

    output = fopen(output_file, "w");

    if (output == NULL)
    {
        printf("Could not create text file.\n");
        fclose(input);
        return;
    }


    int character;

    int inside_tag = 0;
    int inside_style = 0;
    int inside_script = 0;

    char tag_buffer[50];
    int tag_position = 0;


    while ((character = fgetc(input)) != EOF)
    {
        /*
            Start of HTML tag.
        */
        if (character == '<')
        {
            inside_tag = 1;
            tag_position = 0;

            continue;
        }


        /*
            Currently reading an HTML tag.
        */
        if (inside_tag)
        {
            if (
                character != '>' &&
                tag_position < 49
            )
            {
                tag_buffer[tag_position] =
                    (char)character;

                tag_position++;
            }


            /*
                End of HTML tag.
            */
            if (character == '>')
            {
                tag_buffer[tag_position] = '\0';


                /*
                    Check for style tag.
                */
                if (
                    strstr(
                        tag_buffer,
                        "style"
                    ) != NULL
                )
                {
                    if (tag_buffer[0] == '/')
                    {
                        inside_style = 0;
                    }
                    else
                    {
                        inside_style = 1;
                    }
                }


                /*
                    Check for script tag.
                */
                if (
                    strstr(
                        tag_buffer,
                        "script"
                    ) != NULL
                )
                {
                    if (tag_buffer[0] == '/')
                    {
                        inside_script = 0;
                    }
                    else
                    {
                        inside_script = 1;
                    }
                }


                inside_tag = 0;


                /*
                    Add a space between
                    sections of text.
                */
                if (
                    !inside_style &&
                    !inside_script
                )
                {
                    fputc(
                        ' ',
                        output
                    );
                }
            }

            continue;
        }


        /*
            Ignore CSS.
        */
        if (inside_style)
        {
            continue;
        }


        /*
            Ignore JavaScript.
        */
        if (inside_script)
        {
            continue;
        }


        /*
            Write visible text.
        */
        fputc(
            character,
            output
        );
    }


    fclose(input);
    fclose(output);


    printf(
        "HTML parsing completed.\n"
    );

    printf(
        "Clean text saved to: %s\n",
        output_file
    );
}


/*
    Extract the contents of:

    <title>Example Domain</title>
*/
void extract_title(
    const char *input_file,
    char *title,
    int title_size
)
{
    FILE *file;

    file = fopen(
        input_file,
        "r"
    );

    if (file == NULL)
    {
        strcpy(
            title,
            "Unknown Title"
        );

        return;
    }


    char buffer[10000];

    int position = 0;

    int character;

    int inside_title = 0;


    while (
        (character = fgetc(file))
        != EOF
    )
    {
        /*
            Detect beginning of <title>
        */
        if (!inside_title)
        {
            if (character == '<')
            {
                char tag[20];

                int tag_position = 0;

                tag[tag_position++] =
                    (char)character;


                while (
                    (character = fgetc(file))
                    != EOF &&
                    character != '>' &&
                    tag_position < 19
                )
                {
                    tag[tag_position++] =
                        (char)character;
                }


                tag[tag_position] = '\0';


                /*
                    Convert tag to lowercase
                    for comparison.
                */
                for (
                    int i = 0;
                    tag[i] != '\0';
                    i++
                )
                {
                    tag[i] =
                        (char)tolower(
                            (unsigned char)tag[i]
                        );
                }


                if (
                    strcmp(
                        tag,
                        "<title"
                    ) == 0
                )
                {
                    inside_title = 1;
                    position = 0;
                }
            }
        }
        else
        {
            /*
                End of title.
            */
            if (character == '<')
            {
                title[position] = '\0';

                fclose(file);

                /*
                    Remove leading spaces.
                */
                int start = 0;

                while (
                    title[start] == ' ' ||
                    title[start] == '\n' ||
                    title[start] == '\r' ||
                    title[start] == '\t'
                )
                {
                    start++;
                }


                if (start > 0)
                {
                    memmove(
                        title,
                        title + start,
                        strlen(title + start) + 1
                    );
                }


                /*
                    Remove trailing spaces.
                */
                int length =
                    (int)strlen(title);

                while (
                    length > 0 &&
                    (
                        title[length - 1] == ' ' ||
                        title[length - 1] == '\n' ||
                        title[length - 1] == '\r' ||
                        title[length - 1] == '\t'
                    )
                )
                {
                    title[length - 1] = '\0';
                    length--;
                }


                if (strlen(title) == 0)
                {
                    strcpy(
                        title,
                        "Unknown Title"
                    );
                }

                return;
            }


            /*
                Store title characters.
            */
            if (
                position < title_size - 1
            )
            {
                title[position++] =
                    (char)character;
            }
        }
    }


    fclose(file);


    strcpy(
        title,
        "Unknown Title"
    );
}