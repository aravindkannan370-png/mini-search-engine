#include <stdio.h>
#include <string.h>
#include <ctype.h>

#include "../include/index.h"
#include "../include/web_page.h"


IndexEntry index[MAX_WORDS];

int index_size = 0;


/*
    Find a word in the index.
*/
int find_word(const char *word)
{
    for (int i = 0; i < index_size; i++)
    {
        if (strcmp(index[i].word, word) == 0)
        {
            return i;
        }
    }

    return -1;
}


/*
    Add a word to the index.
*/
void add_word(
    const char *word,
    const char *document
)
{
    int position = find_word(word);

    /*
        Create new word.
    */
    if (position == -1)
    {
        if (index_size >= MAX_WORDS)
        {
            return;
        }

        strcpy(
            index[index_size].word,
            word
        );

        index[index_size].document_count = 0;

        position = index_size;

        index_size++;
    }


    /*
        Check whether document already
        contains this word.
    */
    for (
        int i = 0;
        i < index[position].document_count;
        i++
    )
    {
        if (
            strcmp(
                index[position]
                    .documents[i]
                    .document,
                document
            ) == 0
        )
        {
            index[position]
                .documents[i]
                .frequency++;

            return;
        }
    }


    /*
        Add document.
    */
    if (
        index[position].document_count
        < MAX_DOCUMENTS
    )
    {
        int document_position =
            index[position].document_count;

        strcpy(
            index[position]
                .documents[document_position]
                .document,
            document
        );

        index[position]
            .documents[document_position]
            .frequency = 1;

        index[position]
            .document_count++;
    }
}


/*
    Index a text file.
*/
void index_document(
    const char *file_path,
    const char *document_name
)
{
    FILE *file = fopen(
        file_path,
        "r"
    );

    if (file == NULL)
    {
        printf(
            "Could not open: %s\n",
            file_path
        );

        return;
    }


    printf(
        "Indexing: %s\n",
        document_name
    );


    char word[MAX_WORD_LENGTH];

    int position = 0;

    int character;


    while (
        (character = fgetc(file))
        != EOF
    )
    {
        if (
            isalnum(
                (unsigned char)character
            )
        )
        {
            if (
                position <
                MAX_WORD_LENGTH - 1
            )
            {
                word[position++] =
                    (char)tolower(
                        (unsigned char)character
                    );
            }
        }
        else
        {
            if (position > 0)
            {
                word[position] = '\0';

                add_word(
                    word,
                    document_name
                );

                position = 0;
            }
        }
    }


    /*
        Process final word.
    */
    if (position > 0)
    {
        word[position] = '\0';

        add_word(
            word,
            document_name
        );
    }


    fclose(file);
}


/*
    Index text from a string.

    This is used for:
    - webpage URL
    - webpage title
*/
void index_string(
    const char *text,
    const char *document_name
)
{
    char word[MAX_WORD_LENGTH];

    int position = 0;


    for (
        int i = 0;
        text[i] != '\0';
        i++
    )
    {
        unsigned char character =
            (unsigned char)text[i];


        if (
            isalnum(character)
        )
        {
            if (
                position <
                MAX_WORD_LENGTH - 1
            )
            {
                word[position++] =
                    (char)tolower(
                        character
                    );
            }
        }
        else
        {
            if (position > 0)
            {
                word[position] = '\0';

                add_word(
                    word,
                    document_name
                );

                position = 0;
            }
        }
    }


    if (position > 0)
    {
        word[position] = '\0';

        add_word(
            word,
            document_name
        );
    }
}


/*
    Build complete search index.
*/
void build_index(
    const char *folder_path
)
{
    index_size = 0;


    /*
        Local documents.
    */
    index_document(
        "documents/computer.txt",
        "computer.txt"
    );

    index_document(
        "documents/sample.txt",
        "sample.txt"
    );

    index_document(
        "documents/technology.txt",
        "technology.txt"
    );


    /*
        Load webpages.
    */
    WebPage pages[MAX_PAGES];

    int page_count =
        load_web_pages(
            pages
        );


    /*
        Index each webpage.
    */
    for (
        int i = 0;
        i < page_count;
        i++
    )
    {
        /*
            Index webpage content.
        */
        index_document(
            pages[i].text_file,
            pages[i].text_file
        );


        /*
            Index webpage title.
        */
        index_string(
            pages[i].title,
            pages[i].text_file
        );


        /*
            Index webpage URL.
        */
        index_string(
            pages[i].url,
            pages[i].text_file
        );
    }
}


/*
    Return index size.
*/
int get_index_size(void)
{
    return index_size;
}


/*
    Get index entry.
*/
IndexEntry *get_index_entry(
    int position
)
{
    if (
        position < 0 ||
        position >= index_size
    )
    {
        return NULL;
    }

    return &index[position];
}